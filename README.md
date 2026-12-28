# GroundTruth Analyst

**A Multi-Stage Prompt Engineering Workflow for Explainable, Verified Data Analysis**

GroundTruth Analyst transforms CSV datasets into structured, plain-language analytical reports using a multi-stage prompt-engineering workflow. Python handles numerical computation, an LLM generates explanations, and an independent verification stage checks factual claims.

---

## Live Application

**Try GroundTruth Analyst:** [Launch Streamlit Application](https://groundtruth-analyst.streamlit.app/)

The application provides an interactive workspace where users can upload CSV files or select sample datasets, specify an analytical goal, choose an audience, and generate explainable reports.

## Overview

Traditional LLM-based data analysis can produce inaccurate calculations, unsupported statements, and misleading conclusions when models are asked to interpret raw datasets directly.

GroundTruth Analyst addresses this problem through a structured workflow that separates numerical computation from language generation and verification.

The central design principle is:

- **Python computes the numbers.**
- **The LLM explains the results.**
- **The verifier checks every claim.**

The project explores how prompt engineering, deterministic data processing, controlled code execution, and automated verification can improve the reliability and explainability of AI-generated analytical reports.

## Key Features

### 1. CSV-Based Data Analysis

- Upload custom CSV datasets.
- Select predefined sample datasets.
- Generate structured data profiles using Pandas.
- Inspect dataset columns and computed results.
- Specify analytical goals and target audiences.

### 2. Multi-Stage Prompt Engineering

The workflow uses four specialized prompt stages:

| Stage | Component      | Responsibility                                              |
| ----- | -------------- | ----------------------------------------------------------- |
| P1    | Planner        | Understands the dataset, audience, and analytical goal.     |
| P2    | Code Generator | Generates code for the required analysis.                   |
| P3    | Narrator       | Converts computed results into understandable explanations. |
| P4    | Verifier       | Checks generated claims against computed evidence.          |

### 3. Deterministic Computation

- Numerical calculations are performed using Python and Pandas.
- The LLM does not independently calculate reported statistics.
- Computed results provide the basis for generated explanations.

### 4. Claim Verification

- Checks generated statements against computed results.
- Applies rule-based numerical verification.
- Identifies claims that cannot be supported by available evidence.
- Provides verification information alongside report findings.

### 5. Multiple LLM Providers

The application supports multiple model providers:

- Google Gemini
- OpenAI
- Anthropic

Provider credentials and model configurations are supplied through environment variables or Streamlit secrets.

### 6. Explainable Reports

Generated reports include:

- Executive summary.
- Key analytical findings.
- Verification indicators.
- Data limitations and caveats.
- Suggested visualizations.
- Computed results and supporting information.

### 7. Prompt Evaluation

The project compares three workflow configurations:

| Version     | Approach                                                               |
| ----------- | ---------------------------------------------------------------------- |
| Baseline v1 | LLM directly analyzes raw data.                                        |
| Workflow v2 | Python computes results; LLM explains them without the final verifier. |
| Final v3    | Complete multi-stage workflow with verification.                       |

This comparison helps investigate the contribution of structured prompting and verification to report reliability.

## System Architecture

```text
             CSV Dataset
                  |
                  v
          Data Profiling
             (Pandas)
                  |
                  v
       User Goal + Audience
                  |
                  v
          P1: Planner
                  |
                  v
       P2: Code Generator
                  |
                  v
        Controlled Execution
                  |
                  v
       Deterministic Results
                  |
                  v
          P3: Narrator
                  |
                  v
         Generated Report
                  |
                  v
          P4: Verifier
                  |
                  v
      Rule-Based Number Check
                  |
                  v
       Verified Report Output
                  |
                  v
          Streamlit UI
```

The architecture represents the project's final v3 workflow. The baseline and intermediate versions are retained for comparative evaluation.

## Technology Stack

| Category              | Technology                               |
| --------------------- | ---------------------------------------- |
| Programming Language  | Python                                   |
| Data Processing       | Pandas                                   |
| Numerical Computation | Python                                   |
| LLM Providers         | Gemini, OpenAI, Anthropic                |
| Prompt Engineering    | Multi-stage prompting                    |
| Frontend              | Streamlit                                |
| Testing               | Python self-tests and evaluation scripts |
| Version Control       | Git and GitHub                           |
| Development           | Local Python environment                 |

## Project Structure

```text
GroundTruth-Analyst/
│
├── code/
│   ├── app.py
│   ├── selftest.py
│   ├── run_tests.py
│   └── summarise_results.py
│
├── docs/
│   └── Project documentation and diagrams
│
├── prompts/
│   ├── v1/
│   ├── v2/
│   ├── v3/
│   └── final/
│
├── test-data/
│   ├── datasets/
│   ├── test cases/
│   └── results/
│
├── assets/
│   └── groundtruth-analyst.png
│
├── .github/
│   ├── ISSUE_TEMPLATE/
│   └── PULL_REQUEST_TEMPLATE.md
│
├── .gitignore
├── CHANGELOG.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── LICENSE
├── requirements.txt
└── README.md
```

The structure above describes the repository's main components. Keep the actual filenames and subdirectories synchronized with the repository.

## Getting Started

### Prerequisites

- Python 3.10 or later, subject to the project's dependency compatibility.
- pip
- A supported LLM provider API key for live analysis.
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/ravishcodes/GroundTruth-Analyst.git

cd GroundTruth-Analyst
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API Credentials

Create your local secrets file:

```bash
mkdir -p .streamlit
```

Copy the example configuration:

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

Add the required provider credentials and configuration.

Alternatively, configure the following environment variables:

```text
LLM_PROVIDER
LLM_API_KEY
LLM_MODEL
```

Never commit actual API keys or secrets.

### 4. Run the Application

```bash
streamlit run code/app.py
```

The application will open in your browser.

## Testing and Evaluation

The project includes offline self-tests and comparative evaluation workflows.

### Offline Checks

```bash
python code/selftest.py
```

These checks do not require an API key.

### Run Evaluation Modes

**Baseline v1:**

```bash
python code/run_tests.py --mode baseline
```

**Intermediate v2:**

```bash
python code/run_tests.py --mode v2
```

**Final v3:**

```bash
python code/run_tests.py --mode v3
```

### Summarize Evaluation Results

```bash
python code/summarise_results.py
```

Evaluation results are saved under:

```text
test-data/results/
```

The three evaluation modes allow comparison of direct LLM analysis, deterministic computation, and the complete verification workflow.

## Prompt Engineering Approach

The project follows a modular prompt-engineering strategy rather than relying on one large prompt.

Each stage has a clearly defined responsibility:

1. **Planning:** Understand the dataset and formulate an analysis plan.
2. **Code generation:** Produce code for the requested computations.
3. **Narration:** Explain computed findings in natural language.
4. **Verification:** Evaluate generated claims against available evidence.

This separation improves traceability and makes individual stages easier to evaluate and refine.

## Security and Responsible AI

- Use public or synthetic datasets only.
- Do not upload personal or confidential information.
- Store API keys securely using environment variables or Streamlit secrets.
- Validate uploaded CSV files.
- Review generated code and its execution constraints.
- Treat automated verification as a safeguard, not a guarantee of factual correctness.
- Review reports independently before using them for decisions.

## Limitations

- Results depend on dataset quality and completeness.
- LLM-generated explanations may contain contextual errors.
- Verification is limited by the computed results and available evidence.
- External model providers may introduce latency, usage limits, or API costs.
- Automated verification does not guarantee that every real-world claim is true.
- Reports require human review before being used for important decisions.

## Future Improvements

- Expand evaluation datasets and test coverage.
- Improve verification of qualitative claims.
- Introduce stronger execution isolation.
- Add more comprehensive provider and model comparisons.
- Improve report export functionality.
- Add additional data visualization capabilities.
- Develop more extensive automated evaluation metrics.

## Team

**Team Delta Prompters**

| Member          | Role        |
| --------------- | ----------- |
| Ravish Aggarwal | Team Leader |
| Tanishq Singh   | Team Member |
| Rahul Raj       | Team Member |


## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

<p align="center">
&#x20; <strong>GroundTruth Analyst
</p>
