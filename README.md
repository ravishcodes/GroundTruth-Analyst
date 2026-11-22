# GroundTruth Analyst (Team Delta Prompters, SCSE4041)
A prompt workflow that turns a CSV into a verified plain-language report. **Python computes every number, the LLM only explains it, and a verifier checks every claim.**

**Team:** Ravish (S24CSEU1466, leader), Tanishq Singh (S24CSEU2695), Rahul Raj (S24CSEU2609)
**Prototype:** TODO (Streamlit Community Cloud link)

## How it works
CSV + goal + audience -> pandas profile -> **P1 planner** -> **P2 code generator** -> safe execution -> **P3 narrator** -> **P4 verifier** + rule-based number check -> report. Diagrams are in `docs/`.

## Run locally
```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then add your own API key
streamlit run code/app.py
```
Supported providers: `gemini`, `openai`, `anthropic` (set `LLM_PROVIDER`, `LLM_API_KEY`, optional `LLM_MODEL`). Never commit keys.

## Test and evaluate
```bash
python code/selftest.py                 # offline checks, no API key needed
python code/run_tests.py --mode baseline   # v1: naive prompt on raw rows
python code/run_tests.py --mode v2         # computed results only, no verifier
python code/run_tests.py --mode v3         # final workflow with verifier
python code/summarise_results.py           # markdown tables for the report
```
Results are saved in `test-data/results/`. Auto verdicts are suggestions. Review each output before reporting it.

## Folders
`prompts/v1,v2,v3` prompt versions | `prompts/final` final prompts P1-P4 | `code/` app and tools | `test-data/` made-up datasets, test cases, results | `docs/` diagrams and templates | `CHANGELOG.md`

## Data and safety
Only public or made-up data. No personal data is entered into any AI tool. Reports are decision support and need human review.
