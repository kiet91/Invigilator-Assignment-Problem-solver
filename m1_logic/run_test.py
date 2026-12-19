import json
import sys
import z3
from pathlib import Path
from itertools import combinations

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data.read_data import INVIGILATOR, build_overlap_pairs, generate_busy, get_capacity, get_seed, read_data

import pandas as pd
from m1_logic.predicate_logic import IAP

SLICE_SIZE = 5

TEST_CASES = [
    {
        "name": "TC1",
        "i": ["i1", "i2", "i3", "i4"],
        "j": ["j1", "j2"],
        "assign": [("i1", "j1"), ("i2", "j1"), ("i3", "j2"), ("i4", "j2")],
        "busy": [("i1", "j2")],
        "overlap": [("j1", "j2")],
        "expected": "SAT",
    },
    {
        "name": "TC2",
        "i": ["i1", "i2", "i3"],
        "j": ["j1", "j2"],
        "assign": [("i1", "j1"), ("i2", "j1"), ("i1", "j2"), ("i3", "j2")],
        "busy": [],
        "overlap": [],
        "expected": "SAT",
    },
    {
        "name": "TC3",
        "i": ["i1", "i2", "i3"],
        "j": ["j1"],
        "assign": [("i1", "j1"), ("i2", "j1"), ("i3", "j1")],
        "busy": [],
        "overlap": [],
        "expected": "UNSAT",
    },
    {
        "name": "TC4",
        "i": ["i1", "i2", "i3"],
        "j": ["j1"],
        "assign": [("i1", "j1"), ("i2", "j1")],
        "busy": [("i1", "j1")],
        "overlap": [],
        "expected": "UNSAT",
    },
    {
        "name": "TC5",
        "i": ["i1", "i2", "i3", "i4"],
        "j": ["j1", "j2"],
        "assign": [("i1", "j1"), ("i2", "j1"), ("i1", "j2"), ("i3", "j2")],
        "busy": [],
        "overlap": [("j1", "j2")],
        "expected": "UNSAT",
    },
]


def build_iap(df, busy=()):
    invigilators = sorted(df[INVIGILATOR].unique().tolist())
    sessions = sorted(df["Session_ID"].unique().tolist())
    campuses = sorted(df["Cơ sở"].unique().tolist())

    iap = IAP(invigilators, sessions, campuses)

    for i, j in zip(df[INVIGILATOR], df["Session_ID"]):
        iap.assign(i, j)

    for j, c in zip(df["Session_ID"], df["Cơ sở"]):
        iap.at_campus(j, c)

    for session, count in get_capacity(df).items():
        iap.capacity(session, count)

    for j1, j2 in build_overlap_pairs(df):
        iap.overlap(j1, j2)

    for i, j in busy:
        if (i, j) in iap.assign_var:
            iap.busy(i, j)

    return iap


def check_capacity(df, capacity):
    expected = pd.Series(capacity)
    counts = df.groupby("Session_ID")[INVIGILATOR].nunique().reindex(expected.index, fill_value=0)
    failures = counts[counts != expected]
    return counts, failures


def check_no_double_booking(df, overlap_pairs):
    session_people = df.groupby("Session_ID")[INVIGILATOR].apply(set).to_dict()
    violations = []
    for j1, j2 in overlap_pairs:
        for person in session_people.get(j1, set()) & session_people.get(j2, set()):
            violations.append((person, j1, j2))
    return violations


def check_availability(df, busy):
    return sorted(set(zip(df[INVIGILATOR], df["Session_ID"])) & set(busy))


def run_test_cases():
    results = []
    for case in TEST_CASES:
        iap = IAP(case["i"], case["j"], ["c1"])
        for i, j in case["assign"]:
            iap.assign(i, j)
        for i, j in case["busy"]:
            iap.busy(i, j)
        for j, k in case["overlap"]:
            iap.overlap(j, k)
        status = "SAT" if iap.result() else "UNSAT"
        results.append({
            "name": case["name"],
            "expected": case["expected"],
            "z3": status,
            "passed": status == case["expected"],
        })
    return results


def run_toy():
    iap = IAP(["CB1", "CB2", "CB3"], ["M", "A"], ["c1"])
    iap.busy("CB1", "M")
    feasible = iap.solve()
    iap.busy("CB2", "M")
    return {"sat": feasible, "unsat": iap.solve()}


def run_slice(df, busy):
    sessions = sorted(df["Session_ID"].unique().tolist())[:SLICE_SIZE]
    part = df[df["Session_ID"].isin(sessions)]
    iap = build_iap(part, busy)
    feasible = iap.solve()

    target = sessions[0]
    for i in iap.i[get_capacity(part)[target] - 1:]:
        iap.busy(i, target)
    return {
        "sessions": len(iap.j),
        "invigilators": len(iap.i),
        "sat": feasible,
        "unsat": iap.solve(),
    }


def run_dataset(df, busy):
    iap = build_iap(df, busy)
    baseline_valid = iap.result()
    feasibility = iap.solve()

    counts, capacity_failures = check_capacity(df, get_capacity(df))
    overlap_pairs = build_overlap_pairs(df)
    double_booking = check_no_double_booking(df, overlap_pairs)
    unavailable = check_availability(df, busy)
    pandas_valid = not (len(capacity_failures) or double_booking or unavailable)

    result = {
        "invigilators": len(iap.i),
        "sessions": len(iap.j),
        "busy_pairs": len(busy),
        "baseline_z3": "SAT" if baseline_valid else "UNSAT",
        "feasibility_z3": feasibility["status"],
        "feasible_assignments": sum(len(people) for people in feasibility.get("model", {}).values()),
        "capacity": {
            "passed": int(len(counts) - len(capacity_failures)),
            "total": int(len(counts)),
        },
        "no_double_booking": {
            "overlap_pairs": len(overlap_pairs),
            "violations": len(double_booking),
        },
        "availability_violations": len(unavailable),
        "z3_matches_pandas": baseline_valid == pandas_valid,
    }
    if feasibility["status"] == "UNSAT":
        result["unsat_core"] = feasibility["core"]
    return result


def write_sat_result(dataset):
    path = Path(__file__).resolve().parent / "sat_result.json"
    path.unlink(missing_ok=True)
    status = dataset["feasibility_z3"]
    if status == "SAT":
        payload = {"satisfiable": True, "feasible_assignments": dataset["feasible_assignments"]}
    elif status == "UNSAT":
        payload = {"satisfiable": False, "unsat_core": dataset["unsat_core"]}
    else:
        raise RuntimeError(f"Z3 feasibility is {status}, no conclusion to record")
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def validate_m1(results):
    failures = [f"test case {case['name']} failed" for case in results["test_cases"] if not case["passed"]]
    for name in ("toy", "slice"):
        part = results[name]
        if part["sat"]["status"] != "SAT":
            failures.append(f"{name} sat status is {part['sat']['status']}")
        if part["unsat"]["status"] != "UNSAT":
            failures.append(f"{name} unsat status is {part['unsat']['status']}")
    if not results["dataset"]["z3_matches_pandas"]:
        failures.append("dataset z3_matches_pandas is false")
    if failures:
        raise RuntimeError("M1 validation failed: " + "; ".join(failures))



def cnf_ex(variables, r):
    n = len(variables)
    at_least = [z3.Or(*group) for group in combinations(variables, n - r + 1)]
    at_most = [z3.Or(*[z3.Not(v) for v in group]) for group in combinations(variables, r + 1)]
    return at_least + at_most

def run_toy_cnf():
    people, shifts = ["CB1", "CB2", "CB3"], ["M", "A"]
    x = {(i, j): z3.Bool(f"x_{i}_{j}") for i in people for j in shifts}
    clauses = []
    for j in shifts:
        clauses += cnf_ex([x[(i, j)] for i in people], 2)
    clauses.append(z3.Not(x[("CB1", "M")]))
    solver = z3.Solver()
    solver.add(*clauses)
    status = str(solver.check())
    model = solver.model() if status == "sat" else None
    return {
        "num_clauses": len(clauses),
        "status": status.upper(),
        "model": {j: [i for i in people if model and z3.is_true(model.eval(x[(i, j)]))] for j in shifts}, 
    }



def run_m1(seed, busy_rate=0.2):
    df = read_data(seed)
    busy = generate_busy(df, seed, busy_rate)
    results = {
        "test_cases": run_test_cases(),
        "toy": run_toy(),
        "toy_cnf": run_toy_cnf(),
        "slice": run_slice(df, busy),
        "dataset": run_dataset(df, busy),
    }
    write_sat_result(results["dataset"])
    validate_m1(results)
    return results


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(run_m1(get_seed()), ensure_ascii=False, indent=2))
