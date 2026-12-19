import math
import random
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import pandas as pd

from tools.make_seed import seed_for, soft_weights

TEAM_ID = "CO2011-261-L-2510138"
INVIGILATOR = "MS của CÁN BỘ COI THI"


def generate_preferences(invigilators, seed):
    rng = random.Random(seed)
    return {i: rng.choice(["CS1", "CS2", "Balanced"]) for i in invigilators}


def read_data(seed=None):
    df = pd.read_csv(ROOT_DIR / "data" / "processed_data.csv")
    if seed is not None:
        preferences = generate_preferences(df[INVIGILATOR].unique(), seed)
        df["Preference"] = df[INVIGILATOR].map(preferences)
    return df


def read_excel_data():
    return pd.read_excel(ROOT_DIR / "data" / "Dataset_Anonymized_Invigilator_Assignment_Problem.xlsx")


def get_seed(ifWeights: bool = False):
    if ifWeights:
        return soft_weights(TEAM_ID)
    fpath = ROOT_DIR / "data" / "seed.txt"
    if fpath.is_file():
        raw = fpath.read_bytes()
        encoding = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
        return int(raw.decode(encoding).strip())
    return seed_for(TEAM_ID)


def get_capacity(df):
    return df.groupby("Session_ID")[INVIGILATOR].size().to_dict()


def get_workload_targets(df):
    mean_workload = len(df) / df[INVIGILATOR].nunique()
    return mean_workload, math.ceil(mean_workload)


def build_overlap_pairs(df):
    pairs = []
    grouped = df.groupby("MS Ca thi")["Session_ID"].unique()
    for keys in grouped:
        keys = list(keys)
        for idx1 in range(len(keys)):
            for idx2 in range(idx1 + 1, len(keys)):
                pairs.append((keys[idx1], keys[idx2]))
    return pairs


def generate_busy(df, seed, busy_rate=0.2):
    rng = random.Random(seed)
    assigned = set(zip(df[INVIGILATOR], df["Session_ID"]))
    return {
        (i, j)
        for i in sorted(df[INVIGILATOR].unique())
        for j in sorted(df["Session_ID"].unique())
        if (i, j) not in assigned and rng.random() < busy_rate
    }
