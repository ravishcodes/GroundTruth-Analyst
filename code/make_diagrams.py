"""Draws the 4 required diagrams from this project's real design. Run: python code/make_diagrams.py"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent.parent / "docs"
C = {"tool": "#dbeafe", "llm": "#fde68a", "io": "#e5e7eb", "check": "#bbf7d0"}


def box(ax, x, y, w, h, text, kind="io"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=C[kind], ec="#334155", lw=1.3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9, wrap=True)


def arrow(ax, x1, y1, x2, y2, label=""):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.4, color="#334155"))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, label, ha="center", fontsize=7.5, color="#475569")


def legend(ax, y):
    for i, (k, t) in enumerate([("tool", "Python / pandas (no LLM)"), ("llm", "LLM prompt"), ("check", "Verification"), ("io", "Input / output")]):
        box(ax, 0.2 + i * 2.7, y, 2.5, 0.4, t, k)


def fig(name, title, w=14, h=5):
    f, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    ax.set_title(title, fontsize=13, fontweight="bold")
    return f, ax


# 1. Prompt workflow
f, ax = fig("workflow", "Diagram 1: Prompt workflow (GroundTruth Analyst)", 15, 4.6)
steps = [("CSV + goal\n+ audience", "io"), ("Profile\n(pandas)", "tool"), ("P1 Planner\n(LLM)", "llm"), ("P2 Code gen\n(LLM)", "llm"),
         ("Safe run\n(Python)", "tool"), ("P3 Narrator\n(LLM)", "llm"), ("P4 Verifier\n(LLM)", "check"), ("Verified\nreport", "io")]
for i, (t, k) in enumerate(steps):
    x = 0.2 + i * 1.82
    box(ax, x, 2.0, 1.5, 1.1, t, k)
    if i: arrow(ax, x - 0.32, 2.55, x, 2.55)
ax.annotate("", xy=(6.4, 2.0), xytext=(8.2, 2.0), arrowprops=dict(arrowstyle="->", ls="--", color="#b91c1c", connectionstyle="arc3,rad=-0.5"))
ax.text(7.3, 1.05, "if code fails: retry P2 once\nwith the error message", fontsize=8, color="#b91c1c", ha="center")
box(ax, 9.2, 0.7, 2.6, 0.7, "Rule check: every number in\nthe report must exist in results", "check")
arrow(ax, 10.4, 2.0, 10.4, 1.4)
legend(ax, 3.9); f.savefig(OUT / "diagram1_prompt_workflow.png", dpi=170, bbox_inches="tight"); plt.close(f)

# 2. Task decomposition
f, ax = fig("decomp", "Diagram 2: Task decomposition", 13, 5)
box(ax, 4.5, 4.0, 4, 0.7, "Task: CSV -> verified plain-language report", "io")
subs = [("1. Understand data\n(pandas profile)", "tool"), ("2. Decide analyses\n(P1 LLM)", "llm"), ("3. Compute numbers\n(P2 code + Python)", "tool"),
        ("4. Explain findings\n(P3 LLM)", "llm"), ("5. Check claims\n(P4 LLM + rule check)", "check")]
for i, (t, k) in enumerate(subs):
    x = 0.3 + i * 2.5
    box(ax, x, 2.0, 2.2, 1.0, t, k)
    arrow(ax, 6.5, 4.0, x + 1.1, 3.0)
ax.text(6.5, 1.3, "Design rule: the LLM never does arithmetic. Python computes, the LLM explains, a checker verifies.",
        ha="center", fontsize=9, style="italic")
legend(ax, 0.3); f.savefig(OUT / "diagram2_task_decomposition.png", dpi=170, bbox_inches="tight"); plt.close(f)

# 3. Input-output flow
f, ax = fig("io", "Diagram 3: Input-output flow", 14, 5)
rows = [("CSV file", "profile JSON", "Profile"), ("profile + goal + audience", "analysis plan (JSON)", "P1"),
        ("plan + column names + dtypes", "Python code: analyze(df)", "P2"), ("code + dataframe", "result tables", "Run"),
        ("result tables + goal", "report JSON (findings, caveats, charts)", "P3"), ("report + result tables", "verdict per claim", "P4")]
for i, (a, b, s) in enumerate(rows):
    y = 4.1 - i * 0.7
    box(ax, 0.3, y, 4.6, 0.5, a, "io"); box(ax, 5.6, y, 1.3, 0.5, s, "llm" if s.startswith("P") else "tool")
    box(ax, 7.6, y, 5.4, 0.5, b, "io"); arrow(ax, 4.9, y + 0.25, 5.6, y + 0.25); arrow(ax, 6.9, y + 0.25, 7.6, y + 0.25)
ax.text(0.3, 0.1, "Inputs", fontsize=9, fontweight="bold"); ax.text(7.6, 0.1, "Outputs", fontsize=9, fontweight="bold")
f.savefig(OUT / "diagram3_input_output_flow.png", dpi=170, bbox_inches="tight"); plt.close(f)

# 4. System architecture
f, ax = fig("arch", "Diagram 4: System architecture", 13, 5.2)
box(ax, 0.3, 2.0, 2.4, 1.4, "User\n(browser)", "io")
box(ax, 3.4, 1.4, 3.6, 2.6, "Streamlit app\n(code/app.py)\nupload, settings,\nreport + charts UI", "tool")
box(ax, 7.7, 3.0, 2.4, 1.0, "pipeline.py\n(orchestrates P1-P4)", "tool")
box(ax, 7.7, 1.4, 2.4, 1.0, "tools.py\nprofiler, safe exec,\nnumber checker", "tool")
box(ax, 10.7, 3.0, 2.0, 1.0, "llm.py ->\nLLM API", "llm")
box(ax, 10.7, 1.4, 2.0, 1.0, "prompts/final/\nP1-P4 files", "io")
arrow(ax, 2.7, 2.7, 3.4, 2.7); arrow(ax, 7.0, 3.5, 7.7, 3.5); arrow(ax, 7.0, 1.9, 7.7, 1.9)
arrow(ax, 10.1, 3.5, 10.7, 3.5); arrow(ax, 10.7, 2.0, 10.1, 3.3, "loads")
ax.text(6.5, 0.6, "API key is stored only in Streamlit secrets / environment variables, never in the repo.", ha="center", fontsize=9, style="italic")
f.savefig(OUT / "diagram4_system_architecture.png", dpi=170, bbox_inches="tight"); plt.close(f)
print("diagrams saved")
