import sys
from pathlib import Path
import pulp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data.read_data import INVIGILATOR, build_overlap_pairs, get_capacity


def build_hard_constraints(df, busy):
    hard_constraints: pulp.LpProblem = pulp.LpProblem("Hard_Constraints", pulp.LpMinimize)

    invigilator = df[INVIGILATOR].unique()
    session_id = df["Session_ID"].unique()

    x: dict[tuple[str, str], pulp.LpVariable] = pulp.LpVariable.dicts(
        "assign",
        [(i, j) for i in invigilator
                for j in session_id],
        cat='Binary'
    )

    #Capacity
    session_capacity = get_capacity(df)

    for j in session_id:
        required_capacity = session_capacity.get(j, 0)
        hard_constraints += pulp.lpSum(x[(i, j)] for i in invigilator) == required_capacity, f"Capacity_Session_{j}"

    #No double-booking
    overlap_pairs = build_overlap_pairs(df)
    for i in invigilator:
        for (j1,j2) in overlap_pairs:
            hard_constraints += x[(i,j1)] + x[(i,j2)] <= 1, f"No_Double_Booking_{i}_{j1}_{j2}"

    #Availability
    for (i, j) in sorted(busy):
        hard_constraints += x[(i,j)] == 0, f"Availability_{i}_{j}"

    return hard_constraints, x
