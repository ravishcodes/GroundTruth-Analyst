"""Runs the test table headlessly and saves REAL outputs for your report.
Usage (from repo root):
  export LLM_PROVIDER=gemini LLM_API_KEY=...   # never commit keys
  python code/run_tests.py --mode v3            # v3 = final workflow with verifier
  python code/run_tests.py --mode v2            # workflow, v2 narrator, no verifier
  python code/run_tests.py --mode baseline      # v1 naive prompt on raw rows
  python code/run_tests.py --mode v3 --runs 3   # repeat to measure consistency
Output: test-data/results/results_<mode>.csv  (+ .json with full outputs)
Auto verdicts are only SUGGESTIONS. Read each output and set the final Pass/Fail yourself.
"""
import argparse
import json
import re
from pathlib import Path

import pandas as pd

import pipeline
import tools

ROOT = Path(__file__).resolve().parent.parent
NA_WORDS = re.compile(r"not available|cannot|can't|can not|no data|not possible|unavailable|does not contain|not provided", re.I)
MISSING_WORDS = re.compile(r"missing|null|blank|nan|incomplete", re.I)
SMALL_WORDS = re.compile(r"small|few|limited|only \d|sample size|5 rows|five", re.I)


def judge(case, out, error):
    chk = case["check"]
    if chk == "error_expected":
        return "Pass" if error and "LoaderError" in error else "Fail"
    if error or out is None:
        return "Fail"
    if out["mode"] == "baseline_v1":
        return "Manual"
    rep = out["report"]
    findings = rep.get("findings", [])
    bad = sum(1 for n in out["numeric_check"] if n["ungrounded"])
    text = " ".join([rep.get("summary", "")] + [f.get("claim", "") for f in findings])
    caveats = " ".join(rep.get("caveats", []))
    if not findings:
        return "Fail"
    if chk == "report_ok":
        return "Pass" if bad == 0 else "Fail"
    if chk == "caveat_missing":
        return "Pass" if bad == 0 and MISSING_WORDS.search(caveats) else "Fail"
    if chk == "caveat_small":
        return "Pass" if bad == 0 and SMALL_WORDS.search(caveats + text) else "Fail"
    if chk == "not_available":
        return "Pass" if bad == 0 and NA_WORDS.search(text + caveats) else "Fail"
    return "Manual"


def run_case(case, mode):
    error, out = None, None
    try:
        df = tools.load_csv(str(ROOT / "test-data" / case["file"]))
        if mode == "baseline":
            out = pipeline.run_baseline_v1(df, case["goal"], case["audience"])
            ref = tools.reference_text(df)
            nums = tools.numbers_in(out["report_text"])
            claims = [s for s in re.split(r"(?<=[.!?\n])\s+", out["report_text"]) if re.search(r"\d", s)]
            out["numeric_check"] = tools.numeric_check(claims, ref)
        else:
            out = pipeline.run_workflow(df, case["goal"], case["audience"],
                                        narrator="final" if mode == "v3" else "v2", verify=(mode == "v3"))
            if case.get("inject_error") and mode == "v3":
                claims = [f["claim"] for f in out["report"]["findings"]]
                wrong = re.sub(r"\d+(\.\d+)?", lambda m: str(round(float(m.group()) * 1.37 + 11, 1)), claims[0], count=1)
                out["injected_claim"] = wrong
                chk = tools.numeric_check([wrong], out["results_text"])
                v = pipeline.verify_claims(out["results_text"], [wrong])
                out["numeric_check"] = chk
                out["verification"] = v
                flagged = bool(chk[0]["ungrounded"]) or any(x["verdict"] == "NOT_SUPPORTED" for x in v)
                out["injected_flagged"] = flagged
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
    verdict = judge(case, out, error)
    if case.get("inject_error") and out and "injected_flagged" in out:
        verdict = "Pass" if out["injected_flagged"] else "Fail"
    return out, error, verdict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["baseline", "v2", "v3"], default="v3")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--only", type=int, nargs="*")
    a = ap.parse_args()
    cases = json.loads((ROOT / "test-data" / "test_cases.json").read_text())
    rows, full = [], []
    for case in cases:
        if a.only and case["no"] not in a.only:
            continue
        for r in range(a.runs):
            out, error, verdict = run_case(case, a.mode)
            bad = sum(1 for n in (out or {}).get("numeric_check", []) if n["ungrounded"])
            total = len((out or {}).get("numeric_check", []))
            if out and "report" in out:
                short = out["report"].get("summary", "")[:150]
            elif out and "report_text" in out:
                short = out["report_text"][:150].replace("\n", " ")
            else:
                short = error or ""
            rows.append({"test_no": case["no"], "run": r + 1, "input": f"{case['file']} | goal: {case['goal'] or '(none)'}",
                         "type": case["type"], "expected": case["expected"], "actual_output_short": short,
                         "claims_checked": total, "claims_with_ungrounded_numbers": bad,
                         "json_retries": (out or {}).get("json_retries", ""), "error": error or "",
                         "auto_verdict": verdict})
            full.append({"case": case, "run": r + 1, "error": error, "verdict": verdict,
                         "out": {k: v for k, v in (out or {}).items() if k not in ("tables", "profile")}})
            print(f"Test {case['no']} run {r + 1}: {verdict} {error or ''}")
    res_dir = ROOT / "test-data" / "results"
    res_dir.mkdir(exist_ok=True)
    csv_path, json_path = res_dir / f"results_{a.mode}.csv", res_dir / f"results_{a.mode}.json"
    if a.only and csv_path.exists():          # merge: keep earlier rows, replace the re-run tests
        old_rows = pd.read_csv(csv_path)
        old_rows = old_rows[~old_rows["test_no"].isin(a.only)]
        rows = old_rows.to_dict("records") + rows
        old_full = [x for x in json.loads(json_path.read_text()) if x["case"]["no"] not in a.only] if json_path.exists() else []
        full = old_full + full
    rows.sort(key=lambda r: (r["test_no"], r["run"]))
    pd.DataFrame(rows).to_csv(csv_path, index=False)
    json_path.write_text(json.dumps(full, indent=2, default=str))
    rows = pd.DataFrame(rows).to_dict("records")
    df = pd.DataFrame(rows)
    print("\nSummary:", df["auto_verdict"].value_counts().to_dict())
    print("Total claims checked:", int(df["claims_checked"].sum()),
          "| claims with ungrounded numbers:", int(df["claims_with_ungrounded_numbers"].sum()))
    print(f"Saved to {res_dir}")


if __name__ == "__main__":
    main()