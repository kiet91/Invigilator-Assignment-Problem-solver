import z3

"""
    i = [i1, i2,..., in]
    j = [j1, j2,..., jm]
    c = [c1, c2,..., cp]
    assign = {i1: set(j1, j2,...), i2: set(j3, j4,...), ...}
    busy = {i1: set(j1, j2,...), i2: set(j3, j4,...), ...}
    over_lap = {j1: set(j2, j3,...), j2: set(j4, j5,...), ...}
    at_campus = {j1: set(c1, c2,...), j2: set(c3, c4,...), ...}
    prefer = {i1: set(c1, c2,...), i2: set(c3, c4,...), ...}
    capacity = {j1: n1, j2: n2, ...}
"""
class IAP:
    def __init__(self, i: list, j: list, c: list) -> None:
        self.i = i
        self.j = j
        self.c = c

        self._assign: dict = {}
        self._busy: dict = {}
        self._overlap: dict = {}
        self._at_campus: dict = {}
        self._prefer: dict = {}
        self._capacity: dict = {}

        self.solver = z3.Solver()

        self.assign_var = {
            (ii, jj): z3.Bool(f"Assign_{ii}_{jj}")
            for ii in self.i
            for jj in self.j
        }

    def assign(self, i, j) -> None:
        self._assign.setdefault(i, set()).add(j)

    def busy(self, i, j) -> None:
        self._busy.setdefault(i, set()).add(j)

    def overlap(self, j, k) -> None:
        self._overlap.setdefault(j, set()).add(k)
        self._overlap.setdefault(k, set()).add(j)

    def at_campus(self, j, c) -> None:
        self._at_campus.setdefault(j, set()).add(c)

    def prefer(self, i, c) -> None:
        self._prefer.setdefault(i, set()).add(c)

    def capacity(self, j, n) -> None:
        self._capacity[j] = n

    def _rule_capacity(self) -> dict:
        return {
            f"Capacity({jj})": z3.PbEq(
                [(self.assign_var[(ii, jj)], 1) for ii in self.i],
                self._capacity.get(jj, 2),
            )
            for jj in self.j
        }

    def _rule_no_double_booking(self) -> dict:
        rules = {}
        for j1, overlaps in sorted(self._overlap.items()):
            for j2 in sorted(overlaps):
                if j1 < j2:
                    for ii in self.i:
                        rules[f"NoDoubleBooking({ii},{j1},{j2})"] = z3.Not(
                            z3.And(self.assign_var[(ii, j1)], self.assign_var[(ii, j2)])
                        )
        return rules

    def _rule_availability(self) -> dict:
        return {
            f"Busy({ii},{jj})": z3.Not(self.assign_var[(ii, jj)])
            for ii, busy_slots in sorted(self._busy.items())
            for jj in sorted(busy_slots)
        }

    def _rules(self) -> dict:
        return {**self._rule_capacity(), **self._rule_no_double_booking(), **self._rule_availability()}

    def _bind(self) -> None:
        for ii in self.i:
            assigned = self._assign.get(ii, set())
            for jj in self.j:
                var = self.assign_var[(ii, jj)]
                self.solver.add(var if jj in assigned else z3.Not(var))

    def result(self) -> bool:
        self.solver.reset()
        self.solver.add(*self._rules().values())
        self._bind()
        status = self.solver.check()
        if status == z3.unknown:
            raise RuntimeError(f"Z3 returned unknown: {self.solver.reason_unknown()}")
        return status == z3.sat

    def solve(self) -> dict:
        rules = self._rules()
        self.solver.reset()
        self.solver.set(unsat_core=True)
        for name, rule in rules.items():
            self.solver.assert_and_track(rule, name)
        status = self.solver.check()
        if status == z3.unknown:
            return {"status": "UNKNOWN", "reason": self.solver.reason_unknown()}
        if status == z3.sat:
            model = self.solver.model()
            return {
                "status": "SAT",
                "model": {
                    jj: [
                        ii for ii in self.i
                        if z3.is_true(model.eval(self.assign_var[(ii, jj)], model_completion=True))
                    ]
                    for jj in self.j
                },
            }
        core = sorted(str(name) for name in self.solver.unsat_core())
        for name in list(core):
            trial = z3.Solver()
            trial.add(*(rules[other] for other in core if other != name))
            if trial.check() == z3.unsat:
                core.remove(name)
        return {"status": "UNSAT", "core": core}
