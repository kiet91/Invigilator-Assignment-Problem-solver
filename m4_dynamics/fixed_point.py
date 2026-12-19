import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data.read_data import INVIGILATOR, read_data


def iso_week(df):
    return pd.to_datetime(df["Ngày"]).dt.isocalendar().week


class FatigueModel:
    def __init__(self, n, D, a=0.8, b=2.0, r=1.0, mu=1.5, cap=20.0, rho=1.0):
        self.n, self.D = n, D
        self.a, self.b, self.r, self.mu, self.cap, self.rho = a, b, r, mu, cap, rho

    @classmethod
    def from_data(cls, df, **params):
        return cls(df[INVIGILATOR].nunique(), df.groupby(iso_week(df)).size().iloc[-2:].mean(), **params)

    def f(self, F):
        lo = F.min()
        hi = F.max() + self.mu * self.cap
        for _ in range(200):
            tau = 0.5 * (lo + hi)
            if np.clip((tau - F) / self.mu, 0, self.cap).sum() < self.D:
                lo = tau
            else:
                hi = tau
        x = np.clip((0.5 * (lo + hi) - F) / self.mu, 0, self.cap)
        return np.maximum(0.0, self.a * F + self.b * x - self.r * self.rho)

    def jacobian(self, F, h=1e-6):
        J = np.zeros((self.n, self.n))
        for k in range(self.n):
            e = np.zeros(self.n)
            e[k] = h
            J[:, k] = (self.f(F + e) - self.f(F - e)) / (2 * h)
        return J

    def fixed_point(self, F, tol=1e-10):
        for _ in range(500):
            F = self.f(F)
        for _ in range(50):
            G = self.f(F) - F
            if np.linalg.norm(G) < tol:
                return F
            F = F - np.linalg.solve(self.jacobian(F) - np.eye(self.n), G)
        raise RuntimeError("Không hội tụ")

    def eigenvalues(self, F):
        return np.linalg.eigvals(self.jacobian(F))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")

    model = FatigueModel.from_data(read_data())
    F_star = model.fixed_point(np.zeros(model.n))
    closed = (model.b * model.D / model.n - model.r * model.rho) / (1 - model.a)
    print(f"n = {model.n}, D = {model.D:.1f} ca/tuần")
    print(f"F* = {F_star.mean():.4f} (mọi người bằng nhau: {np.allclose(F_star, F_star[0])})")
    print(f"Công thức đóng (bD/n - rρ)/(1-a) = {closed:.4f}")