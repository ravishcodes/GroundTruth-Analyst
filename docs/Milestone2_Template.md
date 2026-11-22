# SCSE4041 Mini Project, Milestone 2
File name when exported to PDF: `M2_<TeamID>_GroundTruthAnalyst.pdf`. Replace every TODO with real content. Keep these 7 headings in this order.

## 1. Cover page
| | |
|---|---|
| Team ID | TODO |
| Team name | Delta Prompters |
| Project title | GroundTruth Analyst |
| Batch | TODO |
| Faculty name | TODO |
| Members | S24CSEU1466 Ravish (leader); S24CSEU2695 Tanishq Singh; S24CSEU2609 Rahul Raj |
| Prototype link | TODO (Streamlit Cloud URL) |
| Repository link | TODO (GitHub URL) |
| Reel link | TODO (exact length: TODO seconds) |

Counts (must match the form): final prompts = **4** | test inputs = **TODO (12 if you run all)** | prompt versions = **3**
Working modules (must match the status table below): TODO

## 2. Prompt and solution design
### (a) Design summary (half to one page)
- **Problem and users:** Students, junior analysts and small business owners have CSV data but LLMs often miscalculate or invent numbers when asked to analyse it directly.
- **Input and output:** Input is a CSV, an optional goal and an audience level. Output is a JSON report (summary, findings with evidence references, caveats, chart suggestions) with a verification verdict for every claim.
- **How many prompts and why:** 4 prompts (P1 planner, P2 code generator, P3 narrator, P4 verifier). Splitting the task lets Python do all arithmetic, lets each prompt do one job, and lets a separate verifier catch unsupported claims.
- **Tool and model, and why:** TODO (name the model you used, e.g. Gemini 2.5 Flash). Reason: TODO (free tier, JSON mode, code generation quality).
- **What changed since Milestone 1:** We narrowed LangChain out and chained the steps in plain Python (less overhead, easier to debug); added an AST-based safe executor; added a rule-based number checker next to the LLM verifier; built the Streamlit app. TODO: add the real feedback you received from faculty or a senior, and what you changed because of it.

### (b) Diagrams
![Prompt workflow](diagram1_prompt_workflow.png)
![Task decomposition](diagram2_task_decomposition.png)
![Input-output flow](diagram3_input_output_flow.png)
![System architecture](diagram4_system_architecture.png)

### (c) Prompt sheets
Paste the content of `docs/prompt_sheets.md` here and fill the TODOs (model, sample runs).

## 3. Implementation
### Module status table (be honest; Q19/Q20 of the form must match this)
| Module | What it does | Status | Notes |
|---|---|---|---|
| CSV upload and profiling | Validates the file, computes schema, missing values, stats | TODO | |
| P1 Planner | Chooses analyses as JSON | TODO | |
| P2 Code generator + safe executor | Writes and runs pandas code with AST safety checks and one retry | TODO | |
| P3 Narrator | Writes the report from computed results only | TODO | |
| P4 Verifier + number checker | Verdict per claim plus rule-based number check | TODO | |
| Streamlit UI | Report, verification, results and charts tabs | TODO | |

### Prompt iteration log
Run `python code/run_tests.py --mode baseline`, `--mode v2`, `--mode v3`, then `python code/summarise_results.py` and use the real numbers.
| Version | What changed | Why it was changed | Result after the change |
|---|---|---|---|
| v1 | Naive prompt on the first 50 raw rows, no tools (`prompts/v1/narrator_v1.txt`) | Starting point | TODO: e.g. X of Y claims had numbers not found in pandas reference stats |
| v2 | Python computes the numbers; the LLM may only use computed results; JSON output (`prompts/v2/`) | LLMs miscalculate when given raw data | TODO: ungrounded claims X of Y; invalid JSON X times in N runs |
| v3 | Added rules (evidence_ref, "not available", caveats), one worked example, and the P4 verifier (`prompts/v3/`) | To stop invented numbers and unsupported claims | TODO: ungrounded claims X of Y; verifier flagged X claims |

Then paste the full text of v1, v2 and v3 below the table (copy from the files in `prompts/`).

## 4. Demonstration and testing
### Test table (minimum 10 inputs, at least 3 edge cases)
Paste the table printed by `python code/summarise_results.py`, after reading each output and correcting Pass/Fail yourself. Keep failures in. They score better than a table of all passes.

### Screenshots
TODO: 2-3 real screenshots of the app, each captioned "Test no. N".

### Known limitations and next steps (write the real ones you saw; candidates below)
1. The rule-based number check ignores small whole numbers and cannot verify derived numbers that are not in the results. Next: add a calculator tool for derived values.
2. Generated code runs with an AST filter but no time limit. Next: run it in a sandboxed subprocess with a timeout.
3. Mixed date formats are not auto-cleaned. Next: add a date-normalisation step before planning.
4. LLM output varies between runs. Next: measure consistency over repeated runs.

## 5. Repository
TODO: one screenshot of the GitHub repository (or Drive folder). Changes since Milestone 1 (3-5 lines): see CHANGELOG.md and add your real commits.

## 6. Supporting document
Paste the Technical Report (`docs/TechnicalReport_Template.md`, filled in) here and upload the same file at Q16.

## 7. Team contribution
| Member | Enrollment | Role | Tasks done in Milestone 2 | Evidence | % |
|---|---|---|---|---|---|
| Ravish | S24CSEU1466 | Streamlit app and deployment | TODO | code/app.py, code/pipeline.py, commits TODO | TODO |
| Tanishq Singh | S24CSEU2695 | Prompts and testing | TODO | prompts/final/P1-P4, prompts/v1-v3, test-data/results TODO | TODO |
| Rahul Raj | S24CSEU2609 | Repo, diagrams, documents, reel | TODO | docs/, CHANGELOG.md, reel TODO | TODO |
Percentages must add up to 100. Edit the roles to match who really did what, because faculty may ask each of you to explain your part.
