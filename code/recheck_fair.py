"""Fair comparison + corrected verdicts, offline (no API calls).  python code/recheck_fair.py
1. Every number in every claim is looked up in pandas reference statistics (same yardstick for all modes).
2. Workflow modes are also checked against their own computed results (the stricter groundedness test).
3. Updates test-data/results/results_<mode>.csv (originals saved as .orig.csv) with the corrected counts and verdicts.
"""
import json
import re
import shutil
from pathlib import Path

import pandas as pd

import run_tests
import tools

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "test-data" / "results"


def claims_of(out):
    if "report" in out:
        return [f.get("claim", "") for f in out["report"].get("findings", []) if isinstance(f, dict)]
    if "report_text" in out:
        return [s for s in re.split(r"(?<=[.!?\n])\s+", out["report_text"]) if re.search(r"\d", s)]
    return []


def checkable(claim):
    return [n for n, d in tools.numbers_in(claim) if not (d == 0 and (0 <= n <= 10 or 1900 <= n <= 2100))]


rows_out, flagged = [], []
for mode in ["baseline", "v2", "v3"]:
    p, cp = RES / f"results_{mode}.json", RES / f"results_{mode}.csv"
    if not p.exists():
        continue
    data = json.loads(p.read_text())
    stats = dict(tests=0, claims=0, claims_bad=0, nums=0, nums_bad=0, res_claims=0, res_bad=0)
    fixes = {}
    for item in data:
        out, case = item.get("out") or {}, item["case"]
        key = (case["no"], item["run"])
        claims = claims_of(out)
        if item.get("error") or not claims:
            continue
        stats["tests"] += 1
        df = tools.load_csv(str(ROOT / "test-data" / case["file"]))
        ref_pool = tools.numbers_in(tools.reference_text(df), thousands=False)
        for c in claims:
            nums = checkable(c)
            if not nums:
                continue
            bad = tools.ungrounded_numbers(c, ref_pool)
            stats["claims"] += 1; stats["nums"] += len(nums); stats["nums_bad"] += len(bad)
            if bad:
                stats["claims_bad"] += 1
                flagged.append((mode, case["no"], c[:150], bad))
        if "results_text" in out:        # workflow: check against its own computed results
            chk = tools.numeric_check(claims, out["results_text"])
            out["numeric_check"] = chk
            stats["res_claims"] += sum(1 for c in claims if checkable(c))
            stats["res_bad"] += sum(1 for k, c in zip(chk, claims) if checkable(c) and k["ungrounded"])
            verdict = run_tests.judge(case, out, None)
            if case.get("inject_error") and out.get("injected_claim"):
                ic = tools.numeric_check([out["injected_claim"]], out["results_text"])[0]["ungrounded"]
                ver = any(v.get("verdict") == "NOT_SUPPORTED" for v in out.get("verification", []) if isinstance(v, dict))
                verdict = "Pass" if (ic or ver) else "Fail"
            fixes[key] = (len(chk), sum(1 for k in chk if k["ungrounded"]), verdict)
        else:                            # baseline: same numbers against the reference
            n_bad = sum(1 for c in claims if tools.ungrounded_numbers(c, ref_pool))
            fixes[key] = (len(claims), n_bad, None)
    if cp.exists() and fixes:
        shutil.copy(cp, RES / f"results_{mode}.orig.csv") if not (RES / f"results_{mode}.orig.csv").exists() else None
        df_csv = pd.read_csv(cp)
        for i, r in df_csv.iterrows():
            k = (int(r.test_no), int(r.run))
            if k in fixes:
                df_csv.loc[i, "claims_checked"], df_csv.loc[i, "claims_with_ungrounded_numbers"] = fixes[k][0], fixes[k][1]
                if fixes[k][2]:
                    df_csv.loc[i, "auto_verdict"] = fixes[k][2]
        df_csv.to_csv(cp, index=False)
    rows_out.append((mode, stats))

pc = lambda a, b: f"{100 * a / b:.1f}" if b else "n/a"
print("## Same yardstick for every mode: numbers looked up in pandas reference statistics\n")
print("| Mode | Tests with a report | Claims with a number | Claims with a number not found | % | Numbers checked | Numbers not found | % |")
print("|---|---|---|---|---|---|---|---|")
for mode, s in rows_out:
    print(f"| {mode} | {s['tests']} | {s['claims']} | {s['claims_bad']} | {pc(s['claims_bad'], s['claims'])} | {s['nums']} | {s['nums_bad']} | {pc(s['nums_bad'], s['nums'])} |")
print("\n## Workflow modes against their own computed results (groundedness)\n")
for mode, s in rows_out:
    if s["res_claims"]:
        print(f"- {mode}: {s['res_bad']} of {s['res_claims']} number-bearing claims had a number not in the computed results ({pc(s['res_bad'], s['res_claims'])}%)")
print("\n## Flagged claims. READ THESE: some may be correct derived numbers (false flags).\n")
for mode, no, c, bad in flagged:
    print(f"- [{mode}] test {no}: {c}  -> not found: {bad}")
print("\nCSV files updated. Now run: python code/summarise_results.py")