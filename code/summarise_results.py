"""Turns test-data/results/results_*.csv into markdown tables for your PDF.  python code/summarise_results.py"""
from pathlib import Path
import pandas as pd

d = Path(__file__).resolve().parent.parent / "test-data" / "results"
files = sorted(f for f in d.glob("results_*.csv") if ".orig" not in f.name)
if not files:
    raise SystemExit("No results yet. Run: python code/run_tests.py --mode v3")
print("## Comparison across prompt versions (copy into the iteration log 'Result' column)\n")
print("| Mode | Test runs | Claims checked | Claims with ungrounded numbers | Ungrounded % | Auto Pass | Auto Fail | Needs manual check |")
print("|---|---|---|---|---|---|---|---|")
for f in files:
    df = pd.read_csv(f)
    c, b = int(df.claims_checked.sum()), int(df.claims_with_ungrounded_numbers.sum())
    v = df.auto_verdict.value_counts()
    print(f"| {f.stem.replace('results_', '')} | {len(df)} | {c} | {b} | {round(100 * b / c, 1) if c else 'n/a'} | {v.get('Pass', 0)} | {v.get('Fail', 0)} | {v.get('Manual', 0)} |")
f = d / "results_v3.csv"
if f.exists():
    df = pd.read_csv(f)
    print("\n## Test table (v3 final). Review each row, then fix Pass/Fail yourself.\n")
    print("| Test | Input | Type | Expected | Actual output (short) | Pass/Fail |\n|---|---|---|---|---|---|")
    for _, r in df.iterrows():
        act = str(r.actual_output_short if pd.notna(r.actual_output_short) else r.error).replace("|", "/").replace("\n", " ")[:110]
        print(f"| {r.test_no} | {r.input} | {r.type} | {r.expected} | {act} | {r.auto_verdict} |")