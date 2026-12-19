#!/usr/bin/env python3
"""
run_all.py - Single entry point for the CO2011 SEM261 assignment.

Usage:
    python run_all.py --seed $(cat data/seed.txt)
    python run_all.py --seed 42 --stage m1
    python run_all.py --seed 42 --stage m2

Prints one JSON document to stdout, saves a copy to gitignore/dump.json only if
that folder already exists, and progress goes to stderr.
Stage order: M1 -> M2 -> M3 -> M4 -> M5
"""

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def run_m1(seed):
    from m1_logic.run_test import run_m1 as run
    return run(seed)


def run_m2(seed):
    from m2_ilp.tuning import run_m2 as run
    return run(seed)


def run_m3(seed):
    from m3_automata.build_automata import run_m3 as run
    return run(seed)


def run_m4(seed):
    from m4_dynamics.dynamic_sys import run_m4 as run
    return run(seed)


def run_m5(seed):
    import socket
    import subprocess
    import time
    import webbrowser
    url = "http://localhost:8501"
    process = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", str(ROOT / "app" / "app.py"),
         "--server.headless", "true", "--server.port", "8501"],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    while process.poll() is None:
        try:
            socket.create_connection(("localhost", 8501), 1).close()
        except OSError:
            time.sleep(1)
            continue
        webbrowser.open(url)
        return {"status": "running", "url": url}
    return {"status": "failed", "url": url}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--seed",
        type=int,
        required=True,
        help="Seed used for reproducible execution",
    )
    parser.add_argument(
        "--stage",
        default="all",
        choices=["all", "m1", "m2", "m3", "m4", "m5"],
    )

    args = parser.parse_args()

    from data.read_data import TEAM_ID

    stages = {
        "m1": run_m1,
        "m2": run_m2,
        "m3": run_m3,
        "m4": run_m4,
        "m5": run_m5,
    }

    selected_stages = (
        list(stages.keys())
        if args.stage == "all"
        else [args.stage]
    )

    output = {"team_id": TEAM_ID, "seed": args.seed, "stage": args.stage}

    for stage in selected_stages:
        print(f"[run_all] {stage} | seed={args.seed}", file=sys.stderr)
        output[stage] = stages[stage](args.seed)

    document = json.dumps(output, ensure_ascii=False, indent=2)
    print(document)
    dump_dir = ROOT / "gitignore"
    if dump_dir.is_dir():
        (dump_dir / "dump.json").write_text(document + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
