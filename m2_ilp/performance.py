import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data.read_data import INVIGILATOR, build_overlap_pairs, generate_busy, get_capacity, get_seed, get_workload_targets, read_data
from m1_logic.run_test import check_availability, check_capacity, check_no_double_booking
from m2_ilp.solver import InvigilatorSolver

TIME_LIMIT = 60


def score_invigilators(schedule, df):
    invigilators = df[INVIGILATOR].unique()
    workload = schedule.groupby(INVIGILATOR).size().reindex(invigilators, fill_value=0)
    mean_workload, fatigue_limit = get_workload_targets(df)

    preference = df.drop_duplicates(INVIGILATOR).set_index(INVIGILATOR)["Preference"]
    wanted = schedule[INVIGILATOR].map(preference)
    campus = schedule["Session_ID"].str.rsplit("_", n=1).str[1]
    mismatched = (wanted != "Balanced") & (campus != wanted)

    return pd.DataFrame({
        "Workload": workload,
        "Deviation": (workload - mean_workload).abs(),
        "Location Penalty": mismatched.groupby(schedule[INVIGILATOR]).sum().reindex(invigilators, fill_value=0),
        "Fatigue Penalty": (workload - fatigue_limit).clip(lower=0),
    }).rename_axis(INVIGILATOR).reset_index()


def evaluate_schedule(schedule, df, busy, weights):
    scores = score_invigilators(schedule, df)
    w_fair, w_loc, w_fat = weights
    sum_d = float(scores["Deviation"].sum())
    sum_p_loc = int(scores["Location Penalty"].sum())
    sum_p_fat = int(scores["Fatigue Penalty"].sum())
    _, capacity_failures = check_capacity(schedule, get_capacity(df))
    return {
        "sum_d": round(sum_d, 4),
        "max_load": int(scores["Workload"].max()),
        "min_load": int(scores["Workload"].min()),
        "std_load": round(float(scores["Workload"].std()), 4),
        "sum_p_loc": sum_p_loc,
        "sum_p_fat": sum_p_fat,
        "objective": round(w_fair * sum_d + w_loc * sum_p_loc + w_fat * sum_p_fat, 4),
        "hard_violations": {
            "capacity": len(capacity_failures),
            "double_booking": len(check_no_double_booking(schedule, build_overlap_pairs(df))),
            "availability": len(check_availability(schedule, busy)),
        },
    }


def summarize_solution(solver):
    result = solver.result
    summary = {
        "status": result.status,
        "optimal": result.optimal,
        "solve_time": round(result.solve_time, 2),
        "num_variables": result.num_variables,
        "num_constraints": result.num_constraints,
    }
    if not result.feasible:
        return summary

    assignment = solver.get_assignment()
    metrics = evaluate_schedule(assignment, solver.df, solver.busy, solver.weights)
    slack = {j: round(var.varValue, 4) for j, var in solver.slack.items() if var.varValue}
    expected_objective = metrics["objective"] + solver.BIG_M * sum(slack.values())
    return {
        **summary,
        "solver_objective": round(result.objective, 4),
        "objective_matches": abs(expected_objective - result.objective) < 1e-3,
        "slack": slack,
        "metrics": metrics,
        "assignment": assignment[[INVIGILATOR, "Session_ID"]].to_dict("records"),
    }


def run_performance_evaluation(seed=None, busy_rate=0.2, main_result=None):
    seed = get_seed() if seed is None else seed
    weights = get_seed(True)
    df = read_data(seed)

    if main_result is None:
        solver = InvigilatorSolver(busy_rate=busy_rate, seed=seed, time_limit=TIME_LIMIT, weights=weights)
        solver.build_model()
        solver.solve()
        main_result = summarize_solution(solver)

    if "metrics" not in main_result:
        raise RuntimeError(f"Main scenario has no schedule to compare: {main_result['status']}")

    baseline = evaluate_schedule(df, df, generate_busy(df, seed, busy_rate), weights)
    model = main_result["metrics"]
    mean_workload, fatigue_limit = get_workload_targets(df)
    return {
        "weights": dict(zip(("w_fair", "w_loc", "w_fat"), weights)),
        "mean_workload": round(mean_workload, 4),
        "fatigue_limit": fatigue_limit,
        "baseline": baseline,
        "model": model,
        "reduction_percent": round((baseline["sum_d"] - model["sum_d"]) / baseline["sum_d"] * 100, 2),
        "beats_baseline": model["max_load"] < baseline["max_load"] and model["sum_d"] < baseline["sum_d"],
        "num_variables": main_result["num_variables"],
        "num_constraints": main_result["num_constraints"],
        "status": main_result["status"],
        "optimal": main_result["optimal"],
        "solve_time": main_result["solve_time"],
    }


def write_grader_outputs(seed, main_result, evaluation):
    output_dir = Path(__file__).resolve().parent
    df = read_data(seed)
    assigned = {(row[INVIGILATOR], row["Session_ID"]) for row in main_result["assignment"]}
    rows = [
        {"invigilator_id": i, "session_id": j, "assigned": int((i, j) in assigned)}
        for i in sorted(df[INVIGILATOR].unique())
        for j in sorted(df["Session_ID"].unique())
    ]
    pd.DataFrame(rows, columns=["invigilator_id", "session_id", "assigned"]).to_csv(
        output_dir / "schedule.csv", index=False
    )

    model, baseline = evaluation["model"], evaluation["baseline"]
    metrics = {
        "max_load": int(model["max_load"]),
        "baseline_max_load": int(baseline["max_load"]),
        "beats_baseline": bool(evaluation["beats_baseline"]),
        "sum_d": model["sum_d"],
        "baseline_sum_d": baseline["sum_d"],
    }
    (output_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(run_performance_evaluation(), ensure_ascii=False, indent=2))
