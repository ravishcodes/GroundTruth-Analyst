"""Generates made-up test datasets (no real personal data). Run: python code/make_test_data.py"""
from pathlib import Path
import numpy as np
import pandas as pd

out = Path(__file__).resolve().parent.parent / "test-data"
out.mkdir(exist_ok=True)
rng = np.random.default_rng(42)

# 1. sales (clean)
n = 200
sales = pd.DataFrame({
    "date": pd.date_range("2025-01-01", periods=n, freq="D").strftime("%Y-%m-%d"),
    "region": rng.choice(["North", "South", "East", "West"], n),
    "category": rng.choice(["Electronics", "Clothing", "Home", "Grocery"], n, p=[.35, .25, .2, .2]),
    "units": rng.integers(1, 30, n),
})
price = {"Electronics": 900, "Clothing": 350, "Home": 500, "Grocery": 80}
sales["revenue"] = sales["units"] * sales["category"].map(price) + rng.integers(0, 200, n)
sales.to_csv(out / "sales.csv", index=False)

# 2. student marks (IDs are made up)
m = 150
marks = pd.DataFrame({
    "student_id": [f"S{i:03d}" for i in range(1, m + 1)],
    "section": rng.choice(["A", "B", "C"], m),
    "subject": rng.choice(["Maths", "Physics", "Programming"], m),
    "marks": np.clip(rng.normal(62, 15, m), 0, 100).round(1),
    "attendance_pct": np.clip(rng.normal(80, 10, m), 40, 100).round(1),
})
marks.to_csv(out / "student_marks.csv", index=False)

# 3. survey
s = 120
survey = pd.DataFrame({
    "respondent_id": range(1, s + 1),
    "age_group": rng.choice(["18-24", "25-34", "35-44", "45+"], s),
    "city": rng.choice(["Delhi", "Mumbai", "Pune", "Jaipur"], s),
    "satisfaction": rng.integers(1, 6, s),
    "would_recommend": rng.choice(["Yes", "No"], s, p=[.65, .35]),
    "monthly_spend": rng.integers(200, 5000, s),
})
survey.to_csv(out / "survey.csv", index=False)

# 4. missing values (edge)
miss = sales.copy()
miss.loc[rng.choice(n, int(n * .2), replace=False), "region"] = np.nan
miss.loc[rng.choice(n, 15, replace=False), "revenue"] = np.nan
miss.to_csv(out / "sales_missing.csv", index=False)

# 5. messy column names (edge)
messy = sales.rename(columns={"date": "Order Date ", "region": "  Region", "category": "Product Category",
                              "units": "Units Sold", "revenue": "Total Sales (Rs)"})
messy.to_csv(out / "messy_columns.csv", index=False)

# 6. mixed date formats (edge)
mixed = sales.head(40).copy()
fmts = ["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%m-%d-%y"]
mixed["date"] = [pd.to_datetime(d).strftime(fmts[i % 4]) for i, d in enumerate(mixed["date"])]
mixed.to_csv(out / "mixed_dates.csv", index=False)

# 7. tiny file (edge)
sales.head(5).to_csv(out / "tiny.csv", index=False)

# 8. empty file and 9. wrong file type (invalid)
(out / "empty.csv").write_bytes(b"")
(out / "not_a_csv.txt").write_text("This is just a text note, not a CSV file.\n")
print("Wrote:", sorted(p.name for p in out.iterdir()))
