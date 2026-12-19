import pulp


class RegularConstraintBuilder:
    def __init__(self, dfa):
        self.dfa = dfa
        self.states = dfa.states
        self.start = dfa.start
        self.accepting = dfa.accepting
        self.alphabet = dfa.alphabet
        self.transitions = [(u, v, c) for (u, c), v in dfa.delta.items()]

    def apply(self, prob, worker_id, days_len, shift_vars):
        y = pulp.LpVariable.dicts(
            f"flow_{worker_id}",
            ((t, u, v, c) for t in range(days_len) for (u, v, c) in self.transitions),
            cat='Binary'
        )

        prob += pulp.lpSum(y[(0, self.start, v, c)] for (u, v, c) in self.transitions if u == self.start) == 1, f"Start_{worker_id}"

        for t in range(1, days_len):
            for q in self.states:
                inflow = pulp.lpSum(y[(t-1, u, v, c)] for (u, v, c) in self.transitions if v == q)
                outflow = pulp.lpSum(y[(t, u, v, c)] for (u, v, c) in self.transitions if u == q)
                prob += inflow == outflow, f"Flow_{worker_id}_{t}_{q}"

        prob += pulp.lpSum(y[(days_len-1, u, v, c)] for (u, v, c) in self.transitions if v in self.accepting) == 1, f"Accept_{worker_id}"

        for t in range(days_len):
            for c in self.alphabet:
                prob += pulp.lpSum(y[(t, u, v, char)] for (u, v, char) in self.transitions if char == c) == shift_vars[t][c], f"Link_{worker_id}_{t}_{c}"

        return y

    def constrain_solver(self, solver, sessions_by_day, night):
        if any(self.dfa.delta[(q, "M")] != self.dfa.delta[(q, "A")] for q in self.states):
            raise ValueError("M and A must lead to the same state")
        for i in solver.invigilators:
            shift_vars = []
            for t, sessions in enumerate(sessions_by_day.values()):
                work = pulp.LpVariable(f"work_{i}_{t}", cat="Binary")
                late = pulp.LpVariable(f"night_{i}_{t}", cat="Binary")
                chosen = [solver.x[(i, j)] for j in sessions]
                late_chosen = [solver.x[(i, j)] for j in sessions if j in night]
                for v in chosen:
                    solver.model += v <= work
                for v in late_chosen:
                    solver.model += v <= late
                solver.model += work <= pulp.lpSum(chosen)
                solver.model += late <= pulp.lpSum(late_chosen)
                shift_vars.append({"M": work - late, "A": 0, "N": late, "-": 1 - work})
            self.apply(solver.model, i, len(shift_vars), shift_vars)

