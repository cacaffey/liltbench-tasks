# Evaluation Results

This branch is auto-managed by the Model Evaluation workflow.
**Do not commit manually** — your changes will be overwritten.

## Structure

- `history.json` — Cumulative results from all evaluation runs (machine-readable)
- `runs/<run_id>/` — Per-run archives with raw checkpoint data
  - `run_summary.json` — Aggregated summary for that run
  - `checkpoints/*.json` — Individual iteration results
- `dashboard.html` — Self-contained visualization (open in any browser)

## Usage

```bash
# Clone just the evaluation data
git clone --branch evaluation --single-branch <repo-url>

# Quick look at latest results
cat history.json | jq '.runs[-1].results'
```
