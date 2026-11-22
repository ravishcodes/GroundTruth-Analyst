"""GroundTruth Analyst pipeline: profile -> P1 plan -> P2 code -> run -> P3 narrate -> P4 verify."""
import json
import time
from pathlib import Path

import tools
from llm import call_llm

PROMPT_DIR = Path(__file__).resolve().parent.parent / "prompts"
SPLIT = "=====USER====="


def load_prompt(rel_path):
    """Returns (system_prompt, user_template) from a prompt file."""
    text = (PROMPT_DIR / rel_path).read_text(encoding="utf-8")
    system, user = text.split(SPLIT)
    return system.strip(), user.strip()


def render(template, **vars):
    for k, v in vars.items():
        template = template.replace("{" + k + "}", str(v))
    return template


def _llm_json(prompt_file, temperature=0.2, **vars):
    system, user = load_prompt(prompt_file)
    system = render(system, **vars)
    user = render(user, **vars)
    last_err = None
    retries = 0
    for _ in range(2):
        raw = call_llm(system, user, temperature=temperature, json_mode=True)
        try:
            return tools.extract_json(raw), raw, retries
        except Exception as e:
            last_err = e
            retries += 1
            user += "\n\nYour previous reply was not valid JSON. Return valid JSON only."
    raise ValueError(f"Model did not return valid JSON: {last_err}")


def _as_dict(x, list_key):
    """Models sometimes return a bare list instead of an object. Normalise both cases."""
    if isinstance(x, list):
        dicts = [i for i in x if isinstance(i, dict)]
        if list_key and dicts and list_key not in dicts[0] and not any(k in dicts[0] for k in ("summary", "findings")):
            return {list_key: x}
        return dicts[0] if dicts else {list_key: []}
    return x if isinstance(x, dict) else {list_key: []}


def _norm_findings(report):
    fixed = []
    for f in report.get("findings", []) or []:
        if isinstance(f, str):
            f = {"claim": f, "evidence_ref": ""}
        if isinstance(f, dict):
            fixed.append(f)
    report["findings"] = fixed
    report.setdefault("summary", "")
    report["caveats"] = [c if isinstance(c, str) else str(c) for c in (report.get("caveats") or [])]
    report["charts"] = [c for c in (report.get("charts") or []) if isinstance(c, dict)]
    return report


def _checks(v):
    items = v.get("checks", []) if isinstance(v, dict) else (v if isinstance(v, list) else [])
    return [c for c in items if isinstance(c, dict)]


def run_baseline_v1(df, goal, audience):
    """v1: naive prompt, raw first rows, no tools. Used for the before/after comparison."""
    system, user = load_prompt("v1/narrator_v1.txt")
    data = df.head(50).to_csv(index=False)
    text = call_llm(render(system, audience=audience), render(user, audience=audience, goal=goal, data=data),
                    temperature=0.7)
    return {"mode": "baseline_v1", "report_text": text}


def run_workflow(df, goal, audience, narrator="final", verify=True, step=lambda msg: None):
    """narrator: 'final' (v3, P3) or 'v2'. verify: run P4 + rule-based numeric check."""
    out = {"mode": f"workflow_{narrator}", "errors": [], "json_retries": 0, "timings": {}}
    t0 = time.time()
    goal = goal.strip() or "Find the most useful insights in this data."

    step("Profiling data with pandas")
    prof = tools.profile_df(df)
    out["profile"] = prof

    step("P1: planning analyses")
    plan, _, r = _llm_json("final/P1_planner.txt", audience=audience, goal=goal, profile=json.dumps(prof))
    plan = _as_dict(plan, "analyses")
    out["plan"], out["json_retries"] = plan, out["json_retries"] + r

    step("P2: writing pandas code")
    sys2, user2 = load_prompt("final/P2_codegen.txt")
    feedback, res, code = "", None, ""
    for attempt in range(2):
        raw = call_llm(sys2, render(user2, plan=json.dumps(plan), columns=json.dumps(prof["exact_column_names"]),
                                    dtypes=json.dumps({c["name"]: c["dtype"] for c in prof["columns"]}),
                                    error_feedback=feedback), temperature=0.1)
        code = tools.extract_code(raw)
        try:
            step("Running code safely")
            res = tools.run_analysis(code, df)
            break
        except Exception as e:
            out["errors"].append(f"code attempt {attempt + 1}: {e}")
            feedback = f"\nYour previous code failed with: {e}\nPrevious code:\n{code}\nFix it."
    out["code"] = code
    if res is None:
        raise RuntimeError("Generated code failed twice: " + "; ".join(out["errors"]))
    tables = tools.results_to_tables(res)
    results_text = tools.tables_to_text(tables)
    out["tables"], out["results_text"] = tables, results_text

    step("P3: writing the report from computed results")
    nfile = "final/P3_narrator.txt" if narrator == "final" else "v2/narrator_v2.txt"
    report, _, r = _llm_json(nfile, audience=audience, goal=goal, results=results_text)
    report = _norm_findings(_as_dict(report, "findings"))
    out["report"], out["json_retries"] = report, out["json_retries"] + r

    claims = [f.get("claim", "") for f in report.get("findings", [])]
    refs_ok = [f.get("evidence_ref") in tables for f in report.get("findings", [])]
    out["evidence_refs_valid"] = refs_ok
    out["numeric_check"] = tools.numeric_check(claims, results_text)

    if verify:
        step("P4: verifying every claim")
        v, _, r = _llm_json("final/P4_verifier.txt", temperature=0.0, results=results_text,
                            claims=json.dumps([{"id": i, "claim": c} for i, c in enumerate(claims)]))
        out["verification"] = _checks(v)
        out["json_retries"] += r
    out["timings"]["total_s"] = round(time.time() - t0, 1)
    return out


def verify_claims(results_text, claims):
    v, _, _ = _llm_json("final/P4_verifier.txt", temperature=0.0, results=results_text,
                        claims=json.dumps([{"id": i, "claim": c} for i, c in enumerate(claims)]))
    return _checks(v)