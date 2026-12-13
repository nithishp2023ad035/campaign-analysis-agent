# Usage Report

## Execution

- Requests processed: 500
- Output rows generated: 500
- External LLM/API calls: 0
- Input tokens: Not applicable
- Output tokens: Not applicable
- External API cost: $0.00

## Implementation

The solution uses a local Python and Pandas processing pipeline. It reads the supplied campaign datasets, evaluates available evidence and constraints, and generates output.csv.

## Development-time AI Review

The pipeline run makes no model calls. The observations in `code/agent/visual_evidence.json` were produced during development by an AI model (Claude) reviewing the supplied images and sampled video frames. Token counts and cost for that development session are not available and are not included above.

## Local Evaluation

- PASS: 500
- FAIL: 0
- Warnings: 325
- Global errors: 0

The local evaluator checks structural and allocation constraints. These results are not an official HackerRank score.

## Cost Note

No external model API usage or API charges were incurred by this implementation. Local computer processing costs are not included.
