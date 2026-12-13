# HackerRank Orchestrate - December 2026

## Solution Overview

A local Python and Pandas pipeline that analyzes campaign evidence and generates budget allocation recommendations for 500 scored requests.

## Requirements

- Python 3.10 or later
- pandas 2.3.3

## Setup

Install dependencies:

    python -m pip install -r requirements.txt

Place the supplied `dataset/` directory beside the `code/` directory. The dataset is provided separately and is not included in code.zip.

## Reproduce the Output

Run from the project root:

    python code/main.py

This generates `output.csv` in the project root.

## Analysis

The solution evaluates campaign performance, confirmed outcomes, secondary metric constraints, ad limits, scope capacity and shared spending caps.

Completed A/B comparisons are connected to delivery performance and creative evidence. The analyzer reports confirmed outcomes, cost per outcome, secondary metric compliance, catalog differences and video measurement windows. It does not claim a winning randomized creative treatment when the available records cannot verify that treatment.

Creative recommendations and budget allocations are generated from the available evidence and applicable constraints.

## Local Evaluation

Run:

    python code/evaluation/main.py

The local evaluator checks output structure, case coverage, budget reconciliation, eligible scopes and applicable spending limits. Its results are local validation results, not an official HackerRank score or proof of optimal marketing decisions.

## Tests

Run the included test scripts individually from the project root, for example:

    python code/test_comparison_analyzer.py

## Model and Reproducibility

The implementation uses local Python processing and Pandas. It makes no external LLM or model API calls. External API cost is $0.00, and model token usage is not applicable.

The solution does not depend on model-generated output. Results are based on the supplied input data and the implemented processing rules.
