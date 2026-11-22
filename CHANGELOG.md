# Changelog (changes since Milestone 1)

## 2026-11-21
- Built the Streamlit app (code/app.py) with upload, audience and goal inputs, report, verification and charts tabs.
- Implemented the pipeline (code/pipeline.py): pandas profiling, P1 planner, P2 code generator, safe code execution, P3 narrator, P4 verifier.
- Added rule-based number checker and AST-based safe executor (code/tools.py) with an offline self-test.
- Added final prompts P1-P4 and prompt versions v1, v2, v3 under prompts/.
- Generated made-up test datasets and 12 test cases under test-data/.
- Added the test runner (code/run_tests.py) and diagram generator (code/make_diagrams.py).

<!-- Add one dated line for every real change you make after this (running tests, fixing bugs, deploying, recording the reel). -->
