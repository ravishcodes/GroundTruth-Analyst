"""Non-LLM tools: CSV loading, profiling, reference stats, safe code execution, number checking."""
import ast
import io
import json
import re

import numpy as np
import pandas as pd

MAX_BYTES = 5 * 1024 * 1024


class LoaderError(Exception):
    pass


class UnsafeCodeError(Exception):
    pass


# ---------------------------------------------------------------- loading
def load_csv(source, name=None):
    """source: file path or file-like/bytes. Raises LoaderError with a friendly message."""
    if isinstance(source, (str,)):
        name = name or source
        with open(source, "rb") as f:
            raw = f.read()
    elif isinstance(source, bytes):
        raw = source
    else:
        name = name or getattr(source, "name", "upload")
        raw = source.read()
    if not (name or "").lower().endswith(".csv"):
        raise LoaderError("Please upload a .csv file. Other file types are not supported.")
    if len(raw) == 0:
        raise LoaderError("The file is empty.")
    if len(raw) > MAX_BYTES:
        raise LoaderError("File is larger than 5 MB. Please upload a smaller sample.")
    try:
        df = pd.read_csv(io.BytesIO(raw))
    except Exception as e:
        raise LoaderError(f"Could not read this file as CSV: {e}")
    if df.shape[1] == 0 or len(df) == 0:
        raise LoaderError("The CSV has no data rows.")
    return df


# ---------------------------------------------------------------- profiling
def profile_df(df):
    cols = []
    for c in df.columns:
        s = df[c]
        info = {"name": str(c), "dtype": str(s.dtype),
                "missing_pct": round(float(s.isna().mean() * 100), 1),
                "unique": int(s.nunique(dropna=True))}
        if pd.api.types.is_numeric_dtype(s):
            if s.notna().any():
                info.update(min=float(s.min()), max=float(s.max()),
                            mean=round(float(s.mean()), 4), median=float(s.median()))
        else:
            info["top_values"] = [str(v) for v in s.dropna().value_counts().head(5).index]
            info["sample_values"] = [str(v) for v in s.dropna().head(3)]
        cols.append(info)
    return {"rows": int(len(df)), "n_columns": int(df.shape[1]),
            "exact_column_names": [str(c) for c in df.columns], "columns": cols}


def reference_text(df):
    """Pandas ground-truth numbers used only to *check* reports (not shown to the LLM)."""
    parts = [df.describe(include="number").round(4).to_csv()] if df.select_dtypes("number").shape[1] else []
    cats = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c]) and 1 < df[c].nunique() <= 20]
    nums = list(df.select_dtypes("number").columns)
    for c in cats:
        parts.append(df[c].value_counts().to_csv())
        parts.append((df[c].value_counts(normalize=True) * 100).round(2).to_csv())
        if nums:
            g = df.groupby(c)[nums].agg(["sum", "mean", "median", "min", "max"]).round(4)
            parts.append(g.to_csv())
            parts.append((df.groupby(c)[nums].sum() / df[nums].sum() * 100).round(2).to_csv())
    parts.append(df.isna().sum().to_csv())
    parts.append((df.isna().mean() * 100).round(1).to_csv())
    parts.append(f"{len(df)}")
    return "\n".join(parts)


# ---------------------------------------------------------------- JSON helpers
def extract_json(text):
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.S).strip()
    try:
        return json.loads(t)
    except Exception:
        pass
    m = re.search(r"[\{\[]", t)
    if not m:
        raise ValueError("No JSON found in model output")
    end = max(t.rfind("}"), t.rfind("]"))
    return json.loads(t[m.start(): end + 1])


def extract_code(text):
    m = re.search(r"```(?:python)?\s*(.*?)```", text, flags=re.S)
    return (m.group(1) if m else text).strip()


# ---------------------------------------------------------------- safe execution
BANNED_NAMES = {"open", "exec", "eval", "compile", "input", "globals", "locals", "vars", "getattr",
                "setattr", "delattr", "__import__", "os", "sys", "subprocess", "breakpoint", "exit", "quit"}
BANNED_ATTRS = {"read_csv", "read_excel", "read_json", "read_pickle", "read_sql", "read_html",
                "to_csv", "to_pickle", "to_excel", "to_json", "to_sql", "to_parquet", "system", "popen", "eval"}
SAFE_BUILTINS = {n: __builtins__[n] if isinstance(__builtins__, dict) else getattr(__builtins__, n)
                 for n in ["abs", "all", "any", "bool", "dict", "enumerate", "float", "int", "len", "list",
                           "max", "min", "range", "round", "set", "sorted", "str", "sum", "tuple", "zip",
                           "isinstance", "reversed", "map", "filter"]}


def validate_code(code):
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            raise UnsafeCodeError("Import statements are not allowed.")
        if isinstance(node, ast.Attribute) and (node.attr.startswith("_") or node.attr in BANNED_ATTRS):
            raise UnsafeCodeError(f"Attribute '{node.attr}' is not allowed.")
        if isinstance(node, ast.Name) and (node.id in BANNED_NAMES or node.id.startswith("__")):
            raise UnsafeCodeError(f"Name '{node.id}' is not allowed.")
    if not any(isinstance(n, ast.FunctionDef) and n.name == "analyze" for n in tree.body):
        raise UnsafeCodeError("Code must define analyze(df).")


def run_analysis(code, df):
    validate_code(code)
    g = {"__builtins__": SAFE_BUILTINS, "pd": pd, "np": np}
    exec(compile(code, "<analysis>", "exec"), g)
    res = g["analyze"](df.copy())
    if not isinstance(res, dict) or not res:
        raise ValueError("analyze(df) must return a non-empty dict.")
    return res


def results_to_tables(res, max_rows=30):
    tables = {}
    for k, v in res.items():
        if isinstance(v, pd.DataFrame):
            t = v.copy()
        elif isinstance(v, pd.Series):
            t = v.to_frame(name=v.name if v.name is not None else "value")
        else:
            t = pd.DataFrame({"value": [v]})
        if not isinstance(t.index, pd.RangeIndex):
            t = t.reset_index()
        t.columns = [" ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in t.columns]
        tables[str(k)] = t.head(max_rows).round(4)
    return tables


def tables_to_text(tables):
    out = []
    for k, t in tables.items():
        out.append(f"### {k} (columns: {', '.join(t.columns)})\n{t.to_csv(index=False)}")
    return "\n".join(out)


# ---------------------------------------------------------------- number checking
_NUM_CLAIM = re.compile(r"(?<![A-Za-z_])-?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)")   # "1,112,410" is one number
_NUM_CSV = re.compile(r"(?<![A-Za-z_])-?\d+(?:\.\d+)?")                                            # commas always separate


def numbers_in(text, thousands=True):
    """thousands=True for report text ('1,112,410' is one number); False for CSV text (comma = separator)."""
    out = []
    if thousands:   # dates like 2025-01-09 are not numbers to verify
        text = re.sub(r"\b\d{4}-\d{2}(?:-\d{2})?\b", " ", text)
    for m in (_NUM_CLAIM if thousands else _NUM_CSV).finditer(text):
        raw = m.group().replace(",", "")
        try:
            val = float(raw)
        except ValueError:
            continue
        dec = len(raw.split(".")[1]) if "." in raw else 0
        out.append((val, dec))
    return out


def _close(n, dec, v):
    tol = max(0.01 * abs(v), 0.51 * 10 ** (-dec))
    return abs(n - v) <= tol


def ungrounded_numbers(claim, pool_values):
    """Numbers in `claim` that cannot be matched to the pool (also as percent of a fraction).
    Ignores small whole numbers (0-10) and years, which are usually words like 'top 3'."""
    bad = []
    for n, dec in numbers_in(claim):
        if dec == 0 and (0 <= n <= 10 or 1900 <= n <= 2100):
            continue
        if not any(_close(n, dec, v) or _close(n, dec, v * 100) for v, _ in pool_values):
            bad.append(n)
    return bad


def numeric_check(claims, pool_text):
    pool = numbers_in(pool_text, thousands=False)
    rows = []
    for i, c in enumerate(claims):
        rows.append({"id": i, "claim": c, "ungrounded": ungrounded_numbers(c, pool)})
    return rows