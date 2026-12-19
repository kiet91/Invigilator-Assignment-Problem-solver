import json
import random
import sys
from pathlib import Path
from itertools import product as iproduct

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data.read_data import INVIGILATOR, get_seed, read_data
from m2_ilp.performance import TIME_LIMIT, summarize_solution
from m2_ilp.solver import InvigilatorSolver
from m3_automata.constrain_to_ilp import RegularConstraintBuilder

SIGMA = ["M", "A", "N", "-"]
K = 4
C = 3
OUT = Path(__file__).resolve().parent
DFA_TIME_LIMIT = 600


class DFA:
    def __init__(self, states, start, accepting, delta, alphabet=SIGMA):
        self.states, self.start = list(states), start
        self.accepting, self.delta, self.alphabet = set(accepting), delta, alphabet

    @classmethod
    def with_trap(cls, states, start, delta, trap="dead"):
        states = list(states)
        full = {(s, c): delta.get((s, c), trap) for s in states + [trap] for c in SIGMA}
        return cls(states + [trap], start, states, full)

    def _explore(self, start, step):
        order, delta = [start], {}
        for t in order:
            for c in self.alphabet:
                delta[(t, c)] = step(t, c)
                if delta[(t, c)] not in order:
                    order.append(delta[(t, c)])
        return order, delta

    def accepts(self, w):
        q = self.start
        for c in w:
            q = self.delta[(q, c)]
        return q in self.accepting

    def to_json(self, path):
        data = {
            "states": [str(s) for s in self.states],
            "alphabet": self.alphabet,
            "start": str(self.start),
            "accepting": sorted(str(s) for s in self.accepting),
            "transitions": {str(s): {c: str(self.delta[(s, c)]) for c in self.alphabet}
                            for s in self.states},
        }
        Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def intersect(self, *others):
        dfas = (self, *others)
        order, delta = self._explore(tuple(x.start for x in dfas),
                                     lambda t, c: tuple(x.delta[(q, c)] for x, q in zip(dfas, t)))
        accepting = [t for t in order if all(q in x.accepting for x, q in zip(dfas, t))]
        return DFA(order, order[0], accepting, delta, self.alphabet)

    def minimize(self):
        block = {s: s in self.accepting for s in self.states}
        while True:
            ids = {}
            new = {s: ids.setdefault((block[s], *(block[self.delta[(s, c)]] for c in self.alphabet)), len(ids))
                   for s in self.states}
            if len(ids) == len(set(block.values())):
                break
            block = new
        rep = {}
        for s in self.states:
            rep.setdefault(block[s], s)
        order, delta = self._explore(block[self.start], lambda b, c: block[self.delta[(rep[b], c)]])
        name = {b: f"q{k}" for k, b in enumerate(order)}
        return DFA(name.values(), "q0", [name[b] for b in order if rep[b] in self.accepting],
                   {(name[b], c): name[n] for (b, c), n in delta.items()}, self.alphabet)

    def is_minimal(self):
        pairs = {(p, q) for p in self.states for q in self.states if p != q}
        marked = {(p, q) for p, q in pairs if (p in self.accepting) != (q in self.accepting)}
        while True:
            new = {(p, q) for p, q in pairs - marked
                   if any((self.delta[(p, c)], self.delta[(q, c)]) in marked for c in self.alphabet)}
            if not new:
                return marked == pairs
            marked |= new


def dfa_consecutive(maxrun=2):
    d = {(f"w{i}", c): "w0" if c == "-" else f"w{i + 1}"
         for i in range(maxrun + 1) for c in SIGMA if c == "-" or i < maxrun}
    return DFA.with_trap([f"w{i}" for i in range(maxrun + 1)], "w0", d)


def dfa_night_then_rest():
    d = {("free", c): "afterN" if c == "N" else "free" for c in SIGMA}
    d[("afterN", "-")] = "free"
    return DFA.with_trap(["free", "afterN"], "free", d)


def dfa_window(k=K, w=7):
    bits = w - 1
    name = lambda m: "m" + format(m, f"0{bits}b")
    d = {}
    for m in range(1 << bits):
        for c in SIGMA:
            win = (m << 1) | (c != "-")
            if bin(win).count("1") <= k:
                d[(name(m), c)] = name(win & ((1 << bits) - 1))
    return DFA.with_trap([name(m) for m in range(1 << bits)], name(0), d)


def dfa_balance(c=C):
    step = {"M": 1, "A": -1, "N": 0, "-": 0}
    d = {(s, x): s + step[x] for s in range(-c, c + 1) for x in SIGMA if abs(s + step[x]) <= c}
    return DFA.with_trap(range(-c, c + 1), 0, d, "trap")


def free_bruteforce(w):
    run = 0
    for i, c in enumerate(w):
        run = run + 1 if c != "-" else 0
        if run > 2: return False
        if c == "N" and i + 1 < len(w) and w[i + 1] != "-": return False
    return all(sum(c != "-" for c in w[i:i + 7]) <= K for i in range(max(1, len(w) - 6)))


def balance_bruteforce(w, c=C):
    return all(abs(w[:i].count("M") - w[:i].count("A")) <= c for i in range(len(w) + 1))


def session_calendar(df):
    sessions = df.drop_duplicates("Session_ID")
    dates = pd.to_datetime(sessions["Ngày"])
    by_day = {d: [] for d in pd.date_range(dates.min(), dates.max()).strftime("%Y-%m-%d")}
    for j, d in zip(sessions["Session_ID"], dates.dt.strftime("%Y-%m-%d")):
        by_day[d].append(j)
    hours = sessions["GIỜ"].str.split("g").str[0].astype(int)
    kinds = dict(zip(sessions["Session_ID"], hours.map(lambda h: "M" if h < 12 else "A" if h < 18 else "N")))
    return by_day, kinds


def invigilator_strings(schedule, df, by_day, kinds):
    works = schedule.groupby(INVIGILATOR)["Session_ID"].agg(set)
    return ["".join(max((kinds[j] for j in sessions if j in works.get(i, ())), key="MAN".index, default="-")
                    for sessions in by_day.values())
            for i in df[INVIGILATOR].unique()]


def run_m3(seed):
    rules = {"consecutive": dfa_consecutive(), "night_rest": dfa_night_then_rest(),
             "7_day_window": dfa_window(), "balance": dfa_balance()}
    for name, x in rules.items():
        x.to_json(OUT / f"dfa_{name}.json")
    prod = rules["consecutive"].intersect(rules["night_rest"], rules["7_day_window"])
    mini = prod.minimize()
    prod.to_json(OUT / "product.json")
    mini.to_json(OUT / "minimal.json")
    minimization = {"product_states": len(prod.states), "minimized_states": len(mini.states)}
    (OUT / "minimization.json").write_text(json.dumps(minimization, indent=2), encoding="utf-8")

    rng = random.Random(seed)
    words = ["".join(rng.choice(SIGMA) for _ in range(rng.randint(0, 20))) for _ in range(20000)]
    words += [w for n in range(9) for w in iproduct(SIGMA, repeat=n)]
    for w in words:
        assert mini.accepts(w) == prod.accepts(w) == free_bruteforce(w), w
        assert rules["balance"].accepts(w) == balance_bruteforce(w), w
    assert mini.is_minimal() and rules["balance"].is_minimal()

    df = read_data(seed)
    by_day, kinds = session_calendar(df)
    night = {j for j, k in kinds.items() if k == "N"}
    summaries, schedules = {}, {"baseline": df}
    for label, limit in (("no_dfa", TIME_LIMIT), ("dfa", DFA_TIME_LIMIT)):
        solver = InvigilatorSolver(seed=seed, time_limit=limit)
        solver.build_model()
        if label == "dfa":
            RegularConstraintBuilder(mini).constrain_solver(solver, by_day, night)
        solver.solve()
        summaries[label] = summarize_solution(solver)
        if "assignment" in summaries[label]:
            schedules[label] = pd.DataFrame(summaries[label].pop("assignment"))

    dfas = {**rules, "minimal": mini}
    acceptance = {}
    for label, schedule in schedules.items():
        strings = invigilator_strings(schedule, df, by_day, kinds)
        acceptance[label] = {"invigilators": len(strings),
                             **{name: sum(d.accepts(w) for w in strings) for name, d in dfas.items()}}
    return {
        "states": {name: len(d.states) for name, d in {**rules, "product": prod, "minimal": mini}.items()},
        "minimization": minimization,
        "acceptance": acceptance,
        "solve": summaries,
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(run_m3(get_seed()), ensure_ascii=False, indent=2))
