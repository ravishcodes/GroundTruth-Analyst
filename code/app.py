"""GroundTruth Analyst - Streamlit app.  Run:  streamlit run code/app.py"""
from pathlib import Path

import pandas as pd
import streamlit as st

import llm
import pipeline
import tools

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = sorted(p.name for p in (ROOT / "test-data").glob("*.csv") if p.stat().st_size > 0)

st.set_page_config(page_title="GroundTruth Analyst", page_icon="📊", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1150px;}
.hero {padding: 1.2rem 1.5rem; border-radius: 14px;
       background: linear-gradient(120deg,#0f172a,#1e3a8a); color: #fff; margin-bottom: 1rem;}
.hero h1 {margin: 0; font-size: 2rem; color: #fff;}
.hero p {margin: .3rem 0 0; opacity: .85;}
.pill {display:inline-block; padding:2px 10px; border-radius:999px; font-size:.78rem; font-weight:600;}
.ok {background:#dcfce7; color:#166534;} .bad {background:#fee2e2; color:#991b1b;} .na {background:#fef9c3; color:#854d0e;}
</style>
<div class="hero"><h1>📊 GroundTruth Analyst</h1>
<p>Python computes the numbers. The LLM only explains them. A verifier checks every claim.</p></div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Setup")
    st.caption(f"Model: `{llm.describe()}`")
    if not llm.config()["key"]:
        st.error("No API key found. Add LLM_API_KEY in Streamlit secrets.")
    mode = st.radio("Mode", ["GroundTruth workflow (v3, final)", "Workflow without verifier (v2)",
                             "Baseline v1 (LLM on raw data)"])
    audience = st.selectbox("Audience", ["beginner", "business owner", "analyst"])
    goal = st.text_area("Goal (optional)", placeholder="e.g. Which category earns the most revenue?")
    src = st.radio("Data", ["Upload CSV", "Use a sample file"])
    upload = st.file_uploader("CSV file", type=None) if src == "Upload CSV" else None
    sample = st.selectbox("Sample", SAMPLES) if src == "Use a sample file" else None
    run = st.button("Run analysis", type="primary", use_container_width=True)
    st.caption("Use public or made-up data only. Reports are decision support, so review before acting.")

if run:
    try:
        df = tools.load_csv(upload) if upload else tools.load_csv(str(ROOT / "test-data" / sample)) if sample else None
        if df is None:
            st.warning("Choose a file first.")
            st.stop()
    except tools.LoaderError as e:
        st.error(f"⚠️ {e}")
        st.stop()
    st.session_state["df"] = df
    try:
        with st.status("Running...", expanded=True) as status:
            if mode.startswith("Baseline"):
                status.update(label="Baseline v1: asking the LLM directly on raw rows")
                st.session_state["out"] = pipeline.run_baseline_v1(df, goal, audience)
            else:
                st.session_state["out"] = pipeline.run_workflow(
                    df, goal, audience, narrator="final" if "v3" in mode else "v2",
                    verify="v3" in mode, step=lambda m: st.write("• " + m))
            status.update(label="Done", state="complete")
    except Exception as e:
        st.error(f"Something failed: {e}")
        st.stop()

out, df = st.session_state.get("out"), st.session_state.get("df")
if not out:
    st.info("Pick a dataset in the sidebar and press **Run analysis**.")
    st.stop()

with st.expander("Data preview", expanded=False):
    st.dataframe(df.head(20), use_container_width=True)

if out["mode"] == "baseline_v1":
    st.subheader("Baseline report (no tools, nothing verified)")
    st.warning("These numbers were produced by the LLM from raw rows. Check them against pandas below.")
    st.write(out["report_text"])
    with st.expander("Pandas reference numbers for manual checking"):
        st.code(tools.reference_text(df))
    st.stop()

report = out["report"]
checks = {c["id"]: c for c in out.get("verification", [])}
num = {n["id"]: n for n in out["numeric_check"]}
tab1, tab2, tab3, tab4 = st.tabs(["Report", "Verification", "Computed results", "Plan, code & profile"])

with tab1:
    st.subheader("Summary")
    st.write(report.get("summary", ""))
    st.subheader("Findings")
    for i, f in enumerate(report.get("findings", [])):
        verdict = checks.get(i, {}).get("verdict")
        pill = {"SUPPORTED": '<span class="pill ok">✔ verified</span>',
                "NOT_SUPPORTED": '<span class="pill bad">✘ not supported</span>',
                "NOT_VERIFIABLE": '<span class="pill na">? not verifiable</span>'}.get(verdict, "")
        st.markdown(f"**{i + 1}.** {f.get('claim', '')} &nbsp; {pill} <small>(source: `{f.get('evidence_ref', '?')}`)</small>",
                    unsafe_allow_html=True)
    if report.get("caveats"):
        st.subheader("Caveats")
        for c in report["caveats"]:
            st.markdown(f"- {c}")
    st.subheader("Suggested charts")
    for ch in report.get("charts", []):
        t = out["tables"].get(ch.get("evidence_ref"))
        x, y = ch.get("x"), ch.get("y")
        if t is not None and x in t.columns and y in t.columns:
            st.caption(f"{ch.get('type', 'bar')} chart: {y} by {x}")
            data = t.set_index(x)[y]
            st.line_chart(data) if ch.get("type") == "line" else st.bar_chart(data)
        else:
            st.caption(f"Suggested: {ch} (columns not found in the cited result)")

with tab2:
    findings = report.get("findings", [])
    flagged = sum(1 for i in range(len(findings)) if num[i]["ungrounded"])
    c1, c2, c3 = st.columns(3)
    c1.metric("Claims", len(findings))
    c2.metric("Claims with ungrounded numbers (rule check)", flagged)
    c3.metric("Invalid-JSON retries", out["json_retries"])
    for i, f in enumerate(findings):
        v = checks.get(i, {})
        st.markdown(f"**Claim {i + 1}:** {f.get('claim')}")
        st.caption(f"LLM verifier: {v.get('verdict', 'not run')} — {v.get('reason', '')}  |  "
                   f"Rule check: {'numbers not found in results: ' + str(num[i]['ungrounded']) if num[i]['ungrounded'] else 'all numbers found in results'}  |  "
                   f"evidence_ref valid: {out['evidence_refs_valid'][i]}")

with tab3:
    for k, t in out["tables"].items():
        st.markdown(f"**{k}**")
        st.dataframe(t, use_container_width=True)

with tab4:
    st.markdown("**Analysis plan (P1)**")
    st.json(out["plan"])
    st.markdown("**Generated pandas code (P2)**")
    st.code(out["code"], language="python")
    if out["errors"]:
        st.warning("Code retries: " + "; ".join(out["errors"]))
    st.markdown("**Data profile**")
    st.json(out["profile"])
    st.caption(f"Total time: {out['timings']['total_s']} s")
