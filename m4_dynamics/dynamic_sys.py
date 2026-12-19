import json
import math
import sys
from pathlib import Path

import numpy as np
import pulp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data.read_data import INVIGILATOR, build_overlap_pairs, generate_busy, get_capacity, get_seed, read_data
from m2_ilp.objective_l1 import build_l1_objective
from m2_ilp.performance import TIME_LIMIT
from m2_ilp.solver import InvigilatorSolver
from m4_dynamics.fixed_point import FatigueModel, iso_week

OUT = Path(__file__).resolve().parent
A, B, K = 0.8, 1.0, 0.5
R, RHO_BAR = 0.934, 3.978
REPEAT, WINDOW = 40, 10


class FatigueSimulator:
    def __init__(self, F0: np.ndarray, weeks: int, step_func):
        self.F0 = F0
        self.weeks = weeks
        self.step_func = step_func
        self.n_agents = len(F0)
        self.history = np.zeros((weeks, self.n_agents))

    def simulate(self) -> np.ndarray:
        self.history[0] = self.F0
        for w in range(self.weeks - 1):
            self.history[w + 1] = self.step_func(self.history[w])
        return self.history

    def plot(self, output_path: str, D: float, F_star: float | None = None) -> None:
        import matplotlib.pyplot as plt

        plt.figure(figsize=(10, 6))
        weeks_arr = np.arange(self.weeks)
        plot_limit = min(self.n_agents, 15)

        for i in range(plot_limit):
            plt.plot(weeks_arr, self.history[:, i], marker='.', alpha=0.7,
                     label=f'CB {i+1}' if i < 5 else None)

        if F_star is not None:
            plt.axhline(F_star, color='black', linestyle='--', linewidth=1.2,
                        label=f'F* = {F_star:.4f}')

        plt.title(f"Quỹ đạo mệt mỏi cuốn chiếu (D = {D:.1f} ca/tuần)")
        plt.xlabel("Tuần (n)")
        plt.ylabel("Độ mệt mỏi (F)")
        if plot_limit >= 5:
            plt.legend(loc='upper right')

        plt.grid(True, linestyle='--', alpha=0.6)
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()


class WeeklyILP:
    def __init__(self, df, seed, chain, k=K, a=A, b=B, r=R, time_limit=TIME_LIMIT):
        self.people = list(df[INVIGILATOR].unique())
        self.preference = df.drop_duplicates(INVIGILATOR).set_index(INVIGILATOR)["Preference"]
        self.day = df.drop_duplicates("Session_ID").set_index("Session_ID")["Ngày"]
        self.busy = generate_busy(df, seed)
        self.weights = get_seed(True)
        self.chain, self.k, self.a, self.b, self.r, self.time_limit = chain, k, a, b, r, time_limit
        self.loads, self.rests, self.objective = [], [], None

    def assign(self, week, F):
        sessions = list(week["Session_ID"].unique())
        model = pulp.LpProblem("Weekly", pulp.LpMinimize)
        x = pulp.LpVariable.dicts("assign", [(i, j) for i in self.people for j in sessions], cat="Binary")
        for j, c in get_capacity(week).items():
            model += pulp.lpSum(x[(i, j)] for i in self.people) == c
        for j1, j2 in build_overlap_pairs(week):
            for i in self.people:
                model += x[(i, j1)] + x[(i, j2)] <= 1
        for key in sorted(self.busy & x.keys()):
            model += x[key] == 0
        load = {i: pulp.lpSum(x[(i, j)] for j in sessions) for i in self.people}
        mean = len(week) / len(self.people)
        _, p_loc, p_fat = build_l1_objective(model, self.people, load, mean, *self.weights)
        for i in self.people:
            mismatched = [j for j in sessions if self.preference[i] != "Balanced" and j.rsplit("_", 1)[1] != self.preference[i]]
            model += p_loc[i] >= pulp.lpSum(x[(i, j)] for j in mismatched)
            model += p_fat[i] >= load[i] - math.ceil(mean)
        model.objective += self.k * pulp.lpSum(f * load[i] for i, f in zip(self.people, F))
        model.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=self.time_limit))
        if pulp.LpStatus[model.status] != "Optimal":
            raise RuntimeError(f"Weekly ILP: {pulp.LpStatus[model.status]}")
        self.objective = pulp.value(model.objective)
        chosen = [[j for j in sessions if (x[(i, j)].value() or 0) > 0.5] for i in self.people]
        return (np.array([len(c) for c in chosen], dtype=float),
                np.array([7 - len({self.day[j] for j in c}) for c in chosen], dtype=float))

    def __call__(self, F):
        load, rest = self.assign(self.chain[len(self.loads)], F)
        self.loads.append(load)
        self.rests.append(rest)
        return np.maximum(0.0, self.a * F + self.b * load - self.r * rest)


def weekly(df):
    return dict(list(df.groupby(iso_week(df))))


def week_chain(df):
    weeks = weekly(df)
    peak = max(weeks.values(), key=len)
    return list(weeks.values()) + [peak] * REPEAT, peak


def simulate(df, seed, chain, r=R, time_limit=TIME_LIMIT, a=A, b=B, k=K):
    step = WeeklyILP(df, seed, chain, k, a, b, r, time_limit)
    return step, FatigueSimulator(np.zeros(len(step.people)), len(chain) + 1, step).simulate()


def calibrate(seed, r=R, n_weeks=30, df=None, time_limit=TIME_LIMIT, a=A, b=B, k=K):
    df = read_data(seed) if df is None else df
    peak = week_chain(df)[1]
    step, _ = simulate(df, seed, [peak] * n_weeks, r, time_limit, a, b, k)
    rho_bar = float(np.mean(step.rests[-WINDOW:]))
    return (a + b - 1) * len(peak) / len(step.people) / rho_bar, rho_bar


def simulate_fatigue(df, seed, time_limit=TIME_LIMIT, r=R, rho_bar=RHO_BAR, a=A, b=B, k=K):
    chain, peak = week_chain(df)
    step, F = simulate(df, seed, chain, r, time_limit, a, b, k)
    n = len(step.people)
    load, rest = np.array(step.loads), np.array(step.rests)
    fit = slice(-2 * WINDOW, None)
    dev_F = (F[:-1] - F[:-1].mean(1, keepdims=True))[fit]
    dev_l = (load - load.mean(1, keepdims=True))[fit]
    gamma = -float(np.sum(dev_F * dev_l) / np.sum(dev_F ** 2))
    u = (F - F.mean(1, keepdims=True))[-2 * WINDOW - 1:]
    u = u - u.mean(0)
    m_hat = float(np.sum(u[:-1] * u[1:]) / np.sum(u[:-1] ** 2))

    model = FatigueModel(n, len(peak), a, b, r, 1 / gamma, rho=rho_bar)
    F_model = model.fixed_point(np.zeros(n))
    eig = model.eigenvalues(F_model)
    F_star = float(F_model.mean())
    final_error = abs(float(F[-WINDOW:].mean()) - F_star)
    stable = bool(abs(m_hat) < 1 and np.abs(eig).max() < 1)

    result = {
        "F_star": round(F_star, 4),
        "stable": stable,
        "final_error": round(final_error, 4),
        "params": {"a": a, "b": b, "r": round(r, 4), "rho_bar": round(rho_bar, 4), "k": k, "weeks": len(chain), "window": WINDOW},
    }
    records = [
        {"week": w + 1, "invigilator_id": i, "F": round(float(F[w + 1, p]), 4),
         "load": int(load[w, p]), "rest": int(rest[w, p])}
        for w in range(len(chain)) for p, i in enumerate(step.people)
    ]
    return result, records, F, {
        "m_hat": round(m_hat, 4),
        "gamma_hat": round(gamma, 4),
        "eigenvalues": sorted({round(float(v), 4) for v in eig.real}),
        "rho_sim": round(float(rest[-WINDOW:].mean()), 4),
        "l_bar": round(len(peak) / n, 4),
    }


def run_m4(seed):
    df = read_data(seed)
    result, records, F, diagnostics = simulate_fatigue(df, seed)
    (OUT / "simulation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (OUT / "trajectory.json").write_text(json.dumps(records), encoding="utf-8")
    sim = FatigueSimulator(np.zeros(F.shape[1]), len(F), None)
    sim.history = F
    sim.plot(str(OUT / "fatigue_convergence.png"), len(week_chain(df)[1]), result["F_star"])
    return {**result, **diagnostics}


def check(seed):
    r, rho_bar = calibrate(seed)
    assert abs(r - R) < 0.01 * R and abs(rho_bar - RHO_BAR) < 0.01 * RHO_BAR, (r, rho_bar)
    df = read_data(seed)
    step = WeeklyILP(df, seed, [df], k=0)
    step.assign(df, np.zeros(len(step.people)))
    m2 = InvigilatorSolver(seed=seed, time_limit=TIME_LIMIT).solve().objective
    assert abs(step.objective - m2) < 1e-6, (step.objective, m2)
    return r, rho_bar, step.objective


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")

    seed = get_seed()
    df = read_data(seed)
    chain, peak = week_chain(df)

    step = WeeklyILP(df, seed, chain)
    simulator = FatigueSimulator(F0=np.zeros(len(step.people)), weeks=len(chain) + 1, step_func=step)
    trajectory = simulator.simulate()
    simulator.plot(str(OUT / "fatigue_convergence.png"), len(peak))

    F_final = trajectory[-1]
    print(f"Mức mệt mỏi trung bình tại tuần cuối: {F_final.mean():.4f}")
    print(f"Mức mệt mỏi trung bình {WINDOW} tuần cuối: {trajectory[-WINDOW:].mean():.4f}")
    print(f"Độ lệch Max-Min tại tuần cuối: {F_final.max() - F_final.min():.4f}")
    print("Hiệu chỉnh r, ρ̄ và mục tiêu M2 khi k = 0:", check(seed))
