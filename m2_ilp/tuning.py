import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data.read_data import INVIGILATOR, ROOT_DIR, get_capacity, get_seed
from m2_ilp.performance import TIME_LIMIT, run_performance_evaluation, score_invigilators, summarize_solution, write_grader_outputs
from m2_ilp.solver import InvigilatorSolver, Verdict

SENSITIVITY_SCENARIOS = [
    ("Kich ban 1: Can bang", 1.0, 1.0, False),
    ("Kich ban 2: Uu tien vi tri", 10.0, 0.5, False),
    ("Kich ban 3: Uu tien met moi", 0.5, 10.0, False),
    ("Kich ban 4: Can bang tuyet doi", 0.0, 0.0, False),
    ("Kich ban 5: Can bang voi trong so khac", 2.0, 2.0, False),
    ("Kich ban 6: Kich hoat noi long", 1.0, 1.0, True),
]


def block_session(solver):
    capacity = get_capacity(solver.df)
    sessions = sorted(solver.sessions)
    candidates = [j for j in sessions if capacity[j] == 2] or sessions
    target = candidates[0]
    assignees = solver.df.loc[solver.df["Session_ID"] == target, INVIGILATOR].tolist()
    keepers = set(assignees[:capacity[target] - 1])
    for i in solver.invigilators:
        if i not in keepers:
            solver.model += solver.x[(i, target)] == 0, f"Crisis_{i}"
    return target


def run_tuning(w_loc, w_fat, tuning_name, is_crisis=False, w_fair=1.0, seed=None, busy_rate=0.2):
    solver = InvigilatorSolver(busy_rate=busy_rate, seed=seed, time_limit=TIME_LIMIT, weights=(w_fair, w_loc, w_fat))
    solver.build_model()
    blocked_session = block_session(solver) if is_crisis else None

    initial = solver.solve()
    if initial.verdict is Verdict.INFEASIBLE:
        solver.relax_capacity()
        solver.solve()

    outcome = {
        "name": tuning_name,
        "w_fair": w_fair,
        "w_loc": w_loc,
        "w_fat": w_fat,
        "initial_status": initial.status,
        "relaxed": bool(solver.slack),
        "blocked_session": blocked_session,
        **summarize_solution(solver),
    }

    if solver.seed == get_seed():
        safe_filename = tuning_name.replace(":", "").replace(" ", "_")
        results_path = ROOT_DIR / "data" / f"{safe_filename}_results.csv"
        workloads_path = ROOT_DIR / "data" / f"{safe_filename}_workloads_deviations.csv"
        if solver.result.feasible:
            assignment = pd.DataFrame(outcome["assignment"])
            assignment.to_csv(results_path, index=False)
            score_invigilators(assignment, solver.df).to_csv(workloads_path, index=False)
        else:
            results_path.unlink(missing_ok=True)
            workloads_path.unlink(missing_ok=True)

    return outcome


def run_scenarios(seed=None, busy_rate=0.2):
    w_fair, w_loc, w_fat = get_seed(True)
    main_result = run_tuning(w_loc, w_fat, "Kich ban 0: Trong so seed", w_fair=w_fair, seed=seed, busy_rate=busy_rate)
    sensitivity = [
        run_tuning(loc, fat, name, is_crisis=crisis, seed=seed, busy_rate=busy_rate)
        for name, loc, fat, crisis in SENSITIVITY_SCENARIOS
    ]
    for outcome in sensitivity:
        outcome.pop("assignment", None)
    return [main_result, *sensitivity]


def run_m2(seed=None, busy_rate=0.2):
    scenarios = run_scenarios(seed, busy_rate)
    evaluation = run_performance_evaluation(seed, busy_rate, main_result=scenarios[0])
    write_grader_outputs(get_seed() if seed is None else seed, scenarios[0], evaluation)
    return {"scenarios": scenarios, "performance": evaluation}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(run_scenarios(), ensure_ascii=False, indent=2))
