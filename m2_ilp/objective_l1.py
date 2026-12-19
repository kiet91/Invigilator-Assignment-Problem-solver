import math

import pulp

"""
    invigilators: danh sách giám thị
    workloads: tổng số ca làm mỗi người
    mean_workload: ca làm việc trung bình
"""

def build_l1_objective(prob, invigilators, workloads, mean_workload, w_fair, w_loc, w_fat):
    d = {i: pulp.LpVariable(f"d_{i}", lowBound=0, cat='Continuous') for i in invigilators}
    
    p_loc = {i: pulp.LpVariable(f"p_loc_{i}", lowBound=0, cat='Continuous') for i in invigilators}
    p_fat = {i: pulp.LpVariable(f"p_fat_{i}", lowBound=0, cat='Continuous') for i in invigilators}

    low = math.floor(mean_workload)
    for i in invigilators:
        prob += d[i] >= workloads[i] - mean_workload, f"L1_pos_{i}"
        prob += d[i] >= mean_workload - workloads[i], f"L1_neg_{i}"
        prob += d[i] >= (mean_workload - low) + (2 * low + 1 - 2 * mean_workload) * (workloads[i] - low), f"L1_chord_{i}"

    fairness = w_fair * pulp.lpSum(d[i] for i in invigilators)
    penalty_loc = w_loc * pulp.lpSum(p_loc[i] for i in invigilators)
    penalty_fat = w_fat * pulp.lpSum(p_fat[i] for i in invigilators)
    
    prob += fairness + penalty_loc + penalty_fat, "Total_Objective"

    return d, p_loc, p_fat
