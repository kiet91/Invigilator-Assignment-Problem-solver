import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data.read_data import INVIGILATOR, ROOT_DIR, generate_preferences, get_seed, read_excel_data


def map_campus(task):
    task_str = str(task).strip()
    if task_str.startswith("LTK"):
        return "Cơ sở 1", "CS1"
    elif task_str.startswith("DiAn"):
        return "Cơ sở 2", "CS2"
    else:
        return "Unknown", "UNK"


def main():
    df = read_excel_data()

    if "Ca thi" in df.columns:
        df["Thứ"] = df["Ca thi"].astype(str).str.split(',').str[0].str.strip()

    campus_info = df["Nhiệm vụ"].apply(map_campus)
    df["Cơ sở"] = campus_info.apply(lambda x: x[0])
    campus_codes = campus_info.apply(lambda x: x[1])

    df["Session_ID"] = df["MS Ca thi"].astype(str) + "_" + campus_codes

    preferences = generate_preferences(df[INVIGILATOR].unique(), get_seed())
    df["Preference"] = df[INVIGILATOR].map(preferences)

    df.to_csv(ROOT_DIR / "data" / "processed_data.csv", index=False)
    return df


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(main().head())
