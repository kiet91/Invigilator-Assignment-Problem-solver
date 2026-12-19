import json
from pathlib import Path
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
def load_trajectory():
    df = pd.DataFrame(json.loads((OUT / "trajectory.json").read_text(encoding="utf-8")))
    F = df.pivot(index="week", columns="invigilator_id", values="F").sort_index()
    L = df.pivot(index="week", columns="invigilator_id", values="load").sort_index()
    R = df.pivot(index="week", columns="invigilator_id", values="rest").sort_index()
    return F, L, R

def gini(x):
    x = np.sort(np.asarray(x, dtype=float))
    n = len(x)
    return float((2*np.arange(1, n + 1) - n - 1).dot(x)/(n*x.sum()))

def fairness_table(F, L):
    W = L.cumsum()
    return pd.DataFrame({
        "F_mean": F.mean(axis=1),
        "F_std": F.std(axis=1),
        "F_spread": F.max(axis=1) - F.min(axis=1),
        "load_)std": L.std(axis=1),
        "W_norm_spread": (W.max(axis=1) - W.min(axis=1))/ W.mean(axis=1),
    })

def evaluate(F_star, last=20):
    F, L, R = load_trajectory()
    t = fairness_table(F, L)
    tail = t.iloc[-last:]
    per_person = pd.DataFrame({"load": L.iloc[-last:].mean(), "rest": R.iloc[-last:].mean(), "F": F.iloc[-last:].mean()})
    return {
        "F_star": F_star,
        "F_mean_last": round(float(tail["F_mean"].mean()), 4),
        "F_std_last": round(float(tail["F_std"].mean()), 4),
        "F_spread_last": round(float(tail["F_spread"].mean()), 4),
        "F_gini_last": round(gini(per_person["F"]), 4),
        "W_norm_spread": {int(w): round(float(t.loc[w, "W_norm_spread"]), 4) for w in (4, 10, 20, 30, int(t.index[-1]))},
        "corr_load_rest": round(float(per_person["load"].corr(per_person["rest"])), 4),
        "corr_F_rest": round(float(per_person["F"].corr(per_person["rest"])), 4),
        }, t

def plot(t, F_star):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    ax[0].plot(t.index, t["F_mean"], label="F trung bình")
    ax[0].axhline(F_star, ls="--", color="gray", label=f"F* = {F_star}")
    ax[0].set_title("Mệt mỏi trung bình hội tụ về F*")
    ax[0].legend()
    ax[1].plot(t.index, t["F_std"], label="độ lệch chuẩn F")
    ax[1].plot(t.index, t["F_spread"], label="max − min F")
    ax[1].set_title("Độ chênh mệt mỏi giữa các giám thị")
    ax[1].legend()
    ax[2].plot(t.index, t["W_norm_spread"])
    ax[2].set_ylim(0, 1)
    ax[2].set_title("Chênh lệch tải cộng dồn (max - min) / trung bình")
    for a in ax:
        a.set_xlabel("Tuần")
        a.grid(alpha = 0.3)
    fig.tight_layout()
    fig.savefig(OUT / "fairness_over_time.png", dpi=150)
    plt.close(fig)

if __name__ == "__main__":
    F_star = json.loads((OUT / "simulation.json").read_text(encoding="utf-8"))["F_star"]
    summary, table = evaluate(F_star)
    plot(table, F_star)
    (OUT / "fairness.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))

