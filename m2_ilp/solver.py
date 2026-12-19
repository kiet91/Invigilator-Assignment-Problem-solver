import sys
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import pandas as pd
import pulp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data.read_data import INVIGILATOR, generate_busy, get_seed, get_workload_targets, read_data
from m2_ilp.hard_constraints import build_hard_constraints
from m2_ilp.objective_l1 import build_l1_objective


class Verdict(str, Enum):
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class SolveResult:
    status: str
    verdict: Verdict
    optimal: bool
    objective: float | None
    solve_time: float
    num_variables: int
    num_constraints: int

    @property
    def feasible(self) -> bool:
        return self.verdict is Verdict.FEASIBLE


class InvigilatorSolver:
    PREFERRED_SOLVERS = ("PULP_CBC_CMD", "COIN_CMD")
    BIG_M = 1000

    def __init__(self, busy_rate=0.2, seed=None, solver=None, time_limit=None, msg=False, weights=None):
        self.busy_rate = busy_rate
        self.seed = get_seed() if seed is None else seed
        self.solver = solver
        self.time_limit = time_limit
        self.msg = msg
        self.weights = get_seed(True) if weights is None else weights
        self.df = None
        self.invigilators = []
        self.sessions = []
        self.busy = None
        self.model = None
        self.x = None
        self.workloads = None
        self.mean_workload = None
        self.fatigue_limit = None
        self.p_loc = None
        self.p_fat = None
        self.slack = {}
        self.result = None

    def load_data(self, df=None):
        self.df = read_data(self.seed) if df is None else df
        self.invigilators = list(self.df[INVIGILATOR].unique())
        self.sessions = list(self.df["Session_ID"].unique())
        self.busy = generate_busy(self.df, self.seed, self.busy_rate)
        return self.df

    def build_model(self):
        if self.df is None:
            self.load_data()
        self.model, self.x = build_hard_constraints(self.df, self.busy)
        self.slack = {}
        self.set_objective()
        self.add_soft_constraints()
        self.result = None
        return self.model

    def set_objective(self):
        self.workloads = {i: pulp.lpSum(self.x[(i, j)] for j in self.sessions) for i in self.invigilators}
        self.mean_workload, self.fatigue_limit = get_workload_targets(self.df)
        _, self.p_loc, self.p_fat = build_l1_objective(
            self.model, self.invigilators, self.workloads, self.mean_workload, *self.weights
        )

    def add_soft_constraints(self):
        preference = self.df.drop_duplicates(INVIGILATOR).set_index(INVIGILATOR)["Preference"]
        for i in self.invigilators:
            mismatched = [
                j for j in self.sessions
                if preference[i] != "Balanced" and j.rsplit("_", 1)[1] != preference[i]
            ]
            self.model += self.p_loc[i] >= pulp.lpSum(self.x[(i, j)] for j in mismatched), f"Soft_Location_{i}"
            self.model += self.p_fat[i] >= self.workloads[i] - self.fatigue_limit, f"Soft_Fatigue_{i}"

    def relax_capacity(self):
        self.slack = {j: pulp.LpVariable(f"s_{j}", lowBound=0, cat='Continuous') for j in self.sessions}
        for j in self.sessions:
            self.model.constraints[f"Capacity_Session_{j}"].addterm(self.slack[j], 1)
        self.model.objective += self.BIG_M * pulp.lpSum(self.slack.values())

    def resolve_solver(self):
        if self.solver is not None:
            return self.solver
        available = pulp.listSolvers(onlyAvailable=True)
        for name in self.PREFERRED_SOLVERS:
            if name in available:
                return pulp.getSolver(name, msg=self.msg, timeLimit=self.time_limit)
        raise RuntimeError("No MILP solver available. Reinstall pulp==2.8.0, which bundles CBC")

    def status_name(self):
        return pulp.LpStatus[self.model.status]

    @staticmethod
    def to_verdict(status):
        if status == "Optimal":
            return Verdict.FEASIBLE
        if status == "Infeasible":
            return Verdict.INFEASIBLE
        return Verdict.UNKNOWN

    def solve(self):
        if self.model is None:
            self.build_model()
        started = time.perf_counter()
        self.model.solve(self.resolve_solver())
        elapsed = time.perf_counter() - started
        status = self.status_name()
        verdict = self.to_verdict(status)
        self.result = SolveResult(
            status=status,
            verdict=verdict,
            optimal=self.model.sol_status == pulp.LpSolutionOptimal,
            objective=pulp.value(self.model.objective) if verdict is Verdict.FEASIBLE else None,
            solve_time=elapsed,
            num_variables=len(self.model.variables()),
            num_constraints=self.model.numConstraints(),
        )
        return self.result

    def get_assignment(self):
        if self.result is None or not self.result.feasible:
            raise RuntimeError("No feasible solution available")
        rows = [
            {"Session_ID": j, INVIGILATOR: i}
            for (i, j), var in self.x.items()
            if (pulp.value(var) or 0) > 0.5
        ]
        return (
            pd.DataFrame(rows)
            .sort_values(["Session_ID", INVIGILATOR])
            .reset_index(drop=True)
        )

    def report(self):
        messages = {
            Verdict.FEASIBLE: "a valid assignment exists",
            Verdict.INFEASIBLE: "no assignment satisfies all hard constraints",
            Verdict.UNKNOWN: "solver stopped before reaching a conclusion",
        }
        r = self.result
        print(f"Invigilators: {len(self.invigilators)} | Sessions: {len(self.sessions)}")
        print(f"Variables: {r.num_variables} | Constraints: {r.num_constraints}")
        print(f"Solver status: {r.status} | Proven optimal: {r.optimal} | Objective: {r.objective}")
        print(f"Solve time: {r.solve_time:.2f}s")
        print(f"Result: {r.verdict.value} ({messages[r.verdict]})")

    def run(self):
        self.build_model()
        self.solve()
        self.report()
        return self.result


if __name__ == "__main__":
    InvigilatorSolver().run()
