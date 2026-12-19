# Invigilator Assignment Optimization

| Module | Method | What it does |
|---|---|---|
| `m1_logic` | SAT (Z3) | Checks that a valid schedule exists: every session is staffed, no one is double-booked, unavailability is respected |
| `m2_ilp` | Integer linear programming (PuLP/CBC) | Balances workload and prefers each invigilator's home campus. Peak workload drops from 19 to 11 shifts |
| `m3_automata` | DFA | Encodes shift-sequence rules (consecutive shifts, rest after night shifts, 7-day window) and minimizes the automaton (259 → 15 states) |
| `m4_dynamics` | Discrete dynamical system (NumPy) | Simulates fatigue over many weeks and computes the equilibrium with a fixed-point model |
| `app` | Streamlit | Web app for changing each module's parameters and recomputing only that module |

### Requirements
Python 3.10–3.12 (tested on 3.12.10). Python 3.13+ cannot install the pinned versions.

### Setup
```powershell
py -3.12 -m venv .venv312
.venv312\Scripts\python -m pip install -r requirements.txt
```

### Run
```powershell
.venv312\Scripts\python run_all.py --seed 238190710
```

Run single module (`m1` to `m5`):
```powershell
.venv312\Scripts\python run_all.py --seed 238190710 --stage m2
```

Run only the web app:
```powershell
.venv312\Scripts\python -m streamlit run app/app.py
```