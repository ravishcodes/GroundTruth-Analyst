"""Offline self-test (no API key needed): python code/selftest.py"""
import pandas as pd
import tools

df = tools.load_csv("test-data/sales.csv")
prof = tools.profile_df(df)
assert prof["rows"] == 200 and "revenue" in prof["exact_column_names"]

good = '''
def analyze(df):
    return {"a1": df.groupby("category")["revenue"].sum().sort_values(ascending=False),
            "a2": df["revenue"].mean()}
'''
res = tools.run_analysis(good, df)
tables = tools.results_to_tables(res)
text = tools.tables_to_text(tables)
assert "a1" in tables and "a2" in tables

for bad in ["import os\ndef analyze(df):\n    return {'a': 1}",
            "def analyze(df):\n    return {'a': open('x').read()}",
            "def analyze(df):\n    return {'a': df.__class__}",
            "def analyze(df):\n    df.to_csv('x.csv')\n    return {'a': 1}",
            "def analyze(df):\n    return {'a': pd.read_csv('test-data/sales.csv')}"]:
    try:
        tools.run_analysis(bad, df)
        raise SystemExit("UNSAFE CODE WAS ALLOWED: " + bad)
    except tools.UnsafeCodeError:
        pass

top = tables["a1"].iloc[0]
claim_ok = f"{top.iloc[0]} had revenue of {top.iloc[1]:,.0f}."
claim_bad = f"{top.iloc[0]} had revenue of {top.iloc[1] * 1.3:,.0f}."
chk = tools.numeric_check([claim_ok, claim_bad, "Q4 was strong in 2025 and 3 categories led."], text)
assert not chk[0]["ungrounded"], chk
assert chk[1]["ungrounded"], chk
assert not chk[2]["ungrounded"], chk

for name in ["empty.csv", "not_a_csv.txt"]:
    try:
        tools.load_csv("test-data/" + name)
        raise SystemExit("loader accepted " + name)
    except tools.LoaderError:
        pass
assert tools.extract_json('```json\n{"a": 1}\n```') == {"a": 1}
# regression: adjacent numbers in CSV text must not merge (bug found during real testing)
pool = "Electronics,1227,1112410\nGrocery,900,56741\n"
assert not tools.ungrounded_numbers("Electronics earned 1,112,410 from 1,227 units.", tools.numbers_in(pool, thousands=False))
assert tools.ungrounded_numbers("Grocery earned 99,999.", tools.numbers_in(pool, thousands=False))
# regression: ISO dates must not be read as numbers (found in real v3 results)
assert [n for n, d in tools.numbers_in("Revenue was highest on 2025-01-09 at 26178 and lowest on 2025-02-06.")] == [26178.0]
print("selftest OK: loader, profiler, safe executor, number checker, JSON parsing")