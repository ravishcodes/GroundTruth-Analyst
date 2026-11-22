# GroundTruth Analyst: Technical Report (Delta Prompters)
*1 to 2 pages. Fill every TODO with real results.*

**1. Architecture.** A Streamlit front end (`code/app.py`) calls `pipeline.py`, which runs: pandas profiling, P1 planner (LLM), P2 code generator (LLM), a safe executor (AST checks, restricted builtins, no imports or file access), P3 narrator (LLM) and P4 verifier (LLM) plus a rule-based number check. Prompts live in `prompts/` and are loaded at run time. See Diagram 4.

**2. Tools and models.** Python, pandas, Streamlit, TODO model and provider, GitHub, Streamlit Community Cloud. The LLM never does arithmetic. Python computes all numbers.

**3. Prompt design.** Four prompts with one job each. Techniques: task decomposition, prompt chaining, structured JSON output, program-aided computation (Gao et al., 2022), few-shot example in P3 (one worked example), explicit refusal rule ("not available"), a retry loop for failed code, and a verifier prompt with a rule-based second check. Narrator prompt versions v1 to v3 are in `prompts/`.

**4. Test results.** TODO numbers: N test inputs (X Pass, Y Fail, of which E edge cases). Comparison from `summarise_results.py`: v1 had TODO% of claims with ungrounded numbers, v2 TODO%, v3 TODO%. Consistency: TODO (repeat runs).

**5. Limitations.** TODO list the real ones from your testing. The rule-based checker can only check numbers present in the results. The LLM verifier can itself be wrong. Generated code has no execution timeout. Results depend on the chosen model and may change between runs. Reports are decision support and need human review.

**6. References.** Gao et al. (2022) PAL: Program-aided Language Models, arXiv:2211.10435. Huang et al. (2023) A Survey on Hallucination in Large Language Models, arXiv:2311.05232. Tool and model documentation: TODO. (Open and read each source before citing it.)
