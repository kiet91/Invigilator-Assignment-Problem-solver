import io
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data.read_data import INVIGILATOR, TEAM_ID, generate_busy, generate_preferences, get_seed, read_data
from m1_logic.run_test import run_dataset
from m2_ilp.performance import evaluate_schedule, summarize_solution
from m2_ilp.solver import InvigilatorSolver, Verdict
from m2_ilp.tuning import block_session
from m3_automata.build_automata import K as WINDOW_K, dfa_consecutive, dfa_night_then_rest, dfa_window, invigilator_strings, session_calendar
from m3_automata.constrain_to_ilp import RegularConstraintBuilder
from m4_dynamics.dynamic_sys import A, B, K, R, RHO_BAR, calibrate, simulate_fatigue
from m4_dynamics.fairness_eval import fairness_table, load_trajectory
from m4_dynamics.fixed_point import iso_week

COLUMNS = [INVIGILATOR, "Session_ID", "MS Ca thi", "Ngày", "GIỜ", "Cơ sở"]
WEIGHTS = get_seed(True)
FIELDS = {
    "M1": {"busy_rate": ("Tỷ lệ bận", 0.2)},
    "M2": {"busy_rate": ("Tỷ lệ bận", 0.2), "w_fair": ("Trọng số công bằng", WEIGHTS[0]),
           "w_loc": ("Trọng số vị trí", WEIGHTS[1]), "w_fat": ("Trọng số mệt mỏi", WEIGHTS[2]),
           "crisis": ("Khủng hoảng (chặn một buổi)", False)},
    "M3": {"consecutive": ("Luật ngày làm liên tiếp", True), "maxrun": ("Số ngày làm liên tiếp tối đa", 2),
           "night_rest": ("Luật nghỉ sau ca tối", True), "window": ("Luật cửa sổ ngày", True),
           "k": ("Số ngày làm tối đa trong cửa sổ", WINDOW_K), "w": ("Độ dài cửa sổ (ngày)", 7)},
    "M4": {"a": ("a", A), "b": ("b", B), "k": ("k (phạt mệt mỏi)", K), "r": ("r", R), "rho_bar": ("ρ̄", RHO_BAR),
           "calibrate": ("Hiệu chỉnh R (thay r, ρ̄)", False)},
}
CHECKS = {
    "M1": [(lambda p: 0 <= p["busy_rate"] < 1, "Tỷ lệ bận phải trong [0, 1).")],
    "M2": [(lambda p: 0 <= p["busy_rate"] < 1, "Tỷ lệ bận phải trong [0, 1)."),
           (lambda p: min(p["w_fair"], p["w_loc"], p["w_fat"]) >= 0, "Trọng số không được âm.")],
    "M3": [(lambda p: p["consecutive"] or p["night_rest"] or p["window"], "Bật ít nhất một luật."),
           (lambda p: p["maxrun"] >= 1 and 2 <= p["w"] <= 8 and 1 <= p["k"] <= p["w"], "Cần số ngày liên tiếp ≥ 1, 2 ≤ cửa sổ ≤ 8, 1 ≤ k ≤ cửa sổ.")],
    "M4": [(lambda p: 0 <= p["a"] < 1, "a phải trong [0, 1).")],
}

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Serif:ital,wght@0,600;0,700;1,700&display=swap');
.block-container {max-width: 1014px; padding: 84px 70px 140px;}
[data-testid="stAppViewContainer"] p, [data-testid="stAppViewContainer"] label {font-family: 'IBM Plex Sans', sans-serif; font-size: 14px; line-height: 1.6;}
[data-testid="stMarkdownContainer"] {max-width: 700px;}
h1, h2, h3 {font-family: 'IBM Plex Serif', serif !important;}
h1 {font-size: 42px !important; font-weight: 700 !important;}
h2 {font-size: 28px !important; font-weight: 600 !important; padding-top: 42px !important;}
h3 {font-size: 14px !important; font-weight: 600 !important;}
[data-testid="stHorizontalBlock"] {gap: 14px;}
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {border-width: 0.8px; border-radius: 7px;}
</style>
"""


def load_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


@st.cache_data
def load_df(csv, seed):
    df = read_data() if csv is None else pd.read_csv(io.BytesIO(csv))
    df["Preference"] = df[INVIGILATOR].map(generate_preferences(df[INVIGILATOR].unique(), seed))
    return df


def with_calendar(df, assignment):
    sessions = df.drop_duplicates("Session_ID")[["Session_ID", "Ngày", "GIỜ", "Cơ sở"]]
    schedule = assignment.merge(sessions, on="Session_ID").sort_values([INVIGILATOR, "Session_ID"])
    schedule["Tuần"] = iso_week(schedule)
    return schedule


def solve(df, seed, time_limit, **options):
    solver = InvigilatorSolver(seed=seed, time_limit=time_limit, **options)
    solver.load_data(df)
    solver.build_model()
    return solver


def assignment(summary):
    return pd.DataFrame(summary.pop("assignment", []), columns=[INVIGILATOR, "Session_ID"])


def run_m1(df, seed, time_limit, p):
    m1 = run_dataset(df, generate_busy(df, seed, p["busy_rate"]))
    return {"feasibility_z3": m1["feasibility_z3"], "feasible_assignments": m1["feasible_assignments"],
            "unsat_core": m1.get("unsat_core")}


def run_m2(df, seed, time_limit, p):
    weights = (p["w_fair"], p["w_loc"], p["w_fat"])
    solver = solve(df, seed, time_limit, busy_rate=p["busy_rate"], weights=weights)
    if p["crisis"]:
        block_session(solver)
    if solver.solve().verdict is Verdict.INFEASIBLE:
        solver.relax_capacity()
        solver.solve()
    summary = summarize_solution(solver)
    schedule = with_calendar(df, assignment(summary))
    if "metrics" not in summary:
        return {"status": summary["status"], "metrics": None, "schedule": schedule}
    model, baseline = summary["metrics"], evaluate_schedule(df, df, solver.busy, weights)
    return {"status": summary["status"], "schedule": schedule, "metrics": {
        "max_load": model["max_load"], "baseline_max_load": baseline["max_load"],
        "beats_baseline": model["max_load"] < baseline["max_load"] and model["sum_d"] < baseline["sum_d"]}}


def run_m3(df, seed, time_limit, p):
    rules = [build() for on, build in ((p["consecutive"], lambda: dfa_consecutive(p["maxrun"])),
                                       (p["night_rest"], dfa_night_then_rest),
                                       (p["window"], lambda: dfa_window(p["k"], p["w"]))) if on]
    product = rules[0].intersect(*rules[1:])
    minimal = product.minimize()
    by_day, kinds = calendar = session_calendar(df)
    solver = solve(df, seed, time_limit)
    RegularConstraintBuilder(minimal).constrain_solver(solver, by_day, {j for j, k in kinds.items() if k == "N"})
    solver.solve()
    summary = summarize_solution(solver)
    strings = invigilator_strings(assignment(summary), df, *calendar)
    return {"product_states": len(product.states), "minimized_states": len(minimal.states),
            "status": summary["status"], "solved": "metrics" in summary,
            "flags": pd.DataFrame({INVIGILATOR: df[INVIGILATOR].unique(), "Chuỗi": strings,
                                   "DFA chấp nhận": [minimal.accepts(s) for s in strings]})}


def run_m4(df, seed, time_limit, p):
    r, rho_bar, params = p["r"], p["rho_bar"], (p["a"], p["b"], p["k"])
    try:
        for _ in range(2 if p["calibrate"] else 0):
            r, rho_bar = calibrate(seed, r, 30, df, time_limit, *params)
        simulation, records, _, _ = simulate_fatigue(df, seed, time_limit, r, rho_bar, *params)
    except (RuntimeError, ZeroDivisionError, np.linalg.LinAlgError) as error:
        return {"error": str(error)}
    trajectory = pd.DataFrame(records)
    F, L = (trajectory.pivot(index="week", columns="invigilator_id", values=v) for v in ("F", "load"))
    return {"simulation": simulation, "fairness": fairness_table(F, L)}


def json_m1(seed):
    sat = load_json("m1_logic/sat_result.json")
    return {"feasibility_z3": "SAT" if sat["satisfiable"] else "UNSAT",
            "feasible_assignments": sat.get("feasible_assignments", "—"), "unsat_core": sat.get("unsat_core")}


def json_m2(seed):
    metrics = load_json("m2_ilp/metrics.json")
    schedule = pd.read_csv(ROOT / "m2_ilp" / "schedule.csv")
    schedule = schedule[schedule["assigned"] == 1].rename(columns={"invigilator_id": INVIGILATOR, "session_id": "Session_ID"})
    return {"status": "JSON", "schedule": with_calendar(load_df(None, seed), schedule[[INVIGILATOR, "Session_ID"]]),
            "metrics": {key: metrics[key] for key in ("max_load", "baseline_max_load", "beats_baseline")}}


def json_m4(seed):
    F, L, _ = load_trajectory()
    return {"simulation": load_json("m4_dynamics/simulation.json"), "fairness": fairness_table(F, L)}


PARTS = {"M1": run_m1, "M2": run_m2, "M3": run_m3, "M4": run_m4}
TEAM_JSON = {"M1": json_m1, "M2": json_m2, "M4": json_m4}


@st.cache_data(show_spinner="Đang tính…")
def compute(name, csv, seed, time_limit, p):
    start = time.perf_counter()
    result = PARTS[name](load_df(csv, seed), seed, time_limit, p)
    return result, time.perf_counter() - start


def base(name):
    defaults = {key: value for key, (_, value) in FIELDS[name].items()}
    if name == "M4":
        defaults["calibrate"] = st.session_state.run[0] is not None or st.session_state.seed != get_seed()
    return defaults


def result_of(name):
    csv, time_limit = st.session_state.run
    p = {**base(name), **st.session_state.params[name]}
    if name in TEAM_JSON and csv is None and st.session_state.seed == get_seed() and not st.session_state.params[name]:
        return TEAM_JSON[name](st.session_state.seed), None
    return compute(name, csv, st.session_state.seed, time_limit, p)


def part_header(title, name):
    left, right = st.columns([5, 1], vertical_alignment="bottom")
    left.header(title)
    with right.popover("Tham số", use_container_width=True), st.form(f"form_{name}", border=False):
        current = {**base(name), **st.session_state.params[name]}
        values = {key: st.toggle(label, current[key]) if isinstance(current[key], bool) else st.text_input(label, str(current[key]))
                  for key, (label, _) in FIELDS[name].items()}
        if st.form_submit_button("Tính lại"):
            try:
                new = {key: v if isinstance(current[key], bool) else type(current[key])(v) for key, v in values.items()}
            except ValueError:
                st.error("Giá trị phải là số đúng kiểu (số nguyên hoặc số thực).")
                return
            error = next((message for ok, message in CHECKS[name] if not ok(new)), None)
            if error:
                st.error(error)
            else:
                st.session_state.params[name] = {key: v for key, v in new.items() if v != base(name)[key]}


def csv_format():
    st.markdown("""
Mỗi dòng là một lượt phân công gốc (baseline); số dòng của một `Session_ID` là số giám thị buổi đó cần.

| Cột | Ý nghĩa | Ví dụ |
|---|---|---|
| `MS của CÁN BỘ COI THI` | Mã cán bộ coi thi | `CB001` |
| `Session_ID` | Mã buổi `ngày_ca_cơ sở`; hậu tố `CS1`/`CS2` dùng cho nguyện vọng cơ sở | `20260518_5_CS1` |
| `MS Ca thi` | Mã ca thi; các buổi cùng mã ca trùng giờ, một người không coi được hai buổi | `20260518_5` |
| `Ngày` | Ngày thi, dạng `YYYY-MM-DD` | `2026-05-18` |
| `GIỜ` | Giờ bắt đầu, dạng `18g15`; trước 12g là sáng, trước 18g là chiều, còn lại là tối | `18g15` |
| `Cơ sở` | Tên cơ sở | `Cơ sở 1` |

Cột `Preference` (nếu có) bị sinh lại từ seed; các cột khác bị bỏ qua.
""")
    st.dataframe(read_data()[COLUMNS].head(3), hide_index=True)


def card(column, title):
    box = column.container(border=True)
    box.subheader(title)
    return box


st.set_page_config(page_title="Phân công giám thị", layout="wide")
st.markdown(STYLE, unsafe_allow_html=True)
st.session_state.setdefault("seed", get_seed())
st.session_state.setdefault("params", {name: {} for name in FIELDS})

left, center, right = st.columns([3, 4, 2], vertical_alignment="bottom")
left.markdown(f"**{TEAM_ID}**")
with center.form("seed_form", border=False):
    field, button = st.columns([3, 1], vertical_alignment="bottom")
    text = field.text_input("Seed", str(st.session_state.seed))
    if button.form_submit_button("OK"):
        try:
            if int(text) != st.session_state.seed:
                st.session_state.seed = int(text)
                st.session_state.pop("run", None)
        except ValueError:
            st.error("Seed phải là số nguyên.")
with right.popover("Định dạng CSV", use_container_width=True):
    csv_format()
timing = st.empty()

st.title("Phân công giám thị, *SEM261*")
st.write("Kéo thả một CSV theo định dạng ở góc phải, hoặc bật CSV có sẵn, rồi bấm Chạy để giải M1–M4. "
         "CSV có sẵn với seed gốc dùng kết quả nhóm đã tính cho M1, M2, M4.")

with st.form("input"):
    upload = st.file_uploader("CSV dữ liệu", type="csv")
    left, right = st.columns(2)
    builtin = left.toggle("Dùng CSV có sẵn", value=True)
    limit = right.text_input("Giới hạn thời gian mỗi lần giải (giây)", "180")
    if st.form_submit_button("Chạy"):
        if not limit.isdigit() or int(limit) < 1:
            st.error("Giới hạn thời gian phải là số nguyên dương.")
        elif builtin:
            st.session_state.run = None, int(limit)
        elif upload is None:
            st.error("Chưa có file CSV. Kéo thả file hoặc bật CSV có sẵn.")
        else:
            missing = set(COLUMNS) - set(pd.read_csv(io.BytesIO(upload.getvalue()), nrows=0).columns)
            if missing:
                st.error(f"CSV thiếu cột: {', '.join(sorted(missing))}")
            else:
                st.session_state.run = upload.getvalue(), int(limit)

if "run" not in st.session_state:
    st.stop()
times = {}

part_header("Phần I: Logic (M1)", "M1")
m1, times["M1"] = result_of("M1")
c1, c2 = st.columns(2)
c1.metric("Khả thi (Z3)", m1["feasibility_z3"])
c2.metric("Số lượt phân công", m1["feasible_assignments"])
if m1["unsat_core"]:
    st.write("Unsat core: " + ", ".join(m1["unsat_core"]))

part_header("Phần II: Lịch ILP (M2)", "M2")
m2, times["M2"] = result_of("M2")
if m2["metrics"] is None:
    st.error(f"Không có lịch trong giới hạn thời gian: {m2['status']}")
else:
    metrics, schedule = m2["metrics"], m2["schedule"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Tải lớn nhất", metrics["max_load"], metrics["max_load"] - metrics["baseline_max_load"], delta_color="inverse")
    c2.metric("Tải lớn nhất của baseline", metrics["baseline_max_load"])
    c3.metric("Tốt hơn baseline", "Có" if metrics["beats_baseline"] else "Không")
    week = st.selectbox("Tuần", sorted(schedule["Tuần"].unique()))
    card(st, "Bảng phân công theo tuần").dataframe(schedule[schedule["Tuần"] == week].drop(columns="Tuần"),
                                                  hide_index=True, use_container_width=True, height=500)

part_header("Phần III: Automata (M3)", "M3")
m3, times["M3"] = result_of("M3")
c1, c2, c3 = st.columns(3)
c1.metric("Trạng thái tích", m3["product_states"])
c2.metric("Sau tối thiểu hóa", m3["minimized_states"])
c3.metric("Lịch hợp lệ (DFA)", "Có" if m3["solved"] and m3["flags"]["DFA chấp nhận"].all() else "Không")
if not m3["solved"]:
    st.error(f"Không có lịch thỏa DFA trong giới hạn thời gian: {m3['status']}")
else:
    card(st, "Chuỗi ca theo người và kết quả DFA").dataframe(m3["flags"], hide_index=True, use_container_width=True, height=500)

part_header("Phần IV: Động lực mệt mỏi (M4)", "M4")
m4, times["M4"] = result_of("M4")
if "error" in m4:
    st.error(f"Mô phỏng dừng: {m4['error']}")
else:
    simulation, table = m4["simulation"], m4["fairness"]
    c1, c2, c3 = st.columns(3)
    c1.metric("F*", simulation["F_star"])
    c2.metric("Ổn định", "Có" if simulation["stable"] else "Không")
    c3.metric("Sai số cuối", simulation["final_error"])
    left, right = st.columns(2)
    card(left, "Mệt mỏi trung bình").line_chart(table.assign(F_star=simulation["F_star"])[["F_mean", "F_star"]], height=300)
    card(right, "Độ chênh theo thời gian").line_chart(table[["F_std", "F_spread"]], height=300)

timing.caption(" · ".join(f"{name} {'JSON' if t is None else f'{t:.1f}s'}" for name, t in times.items())
               + f" · Tổng {sum(t for t in times.values() if t):.1f}s")
