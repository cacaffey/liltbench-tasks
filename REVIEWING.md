# Reviewing Tasks for Multilingual Terminal Bench

This guide describes how to review task PRs. Every task must pass automated execution checks and receive a manual layered QC review before merging.

## Suggested Review Order

1. **Read the Task Overview** — An automated comment is posted on every PR with the file tree, metadata, and base instruction text. 
2. **Check the Static & Validation CI** — Ensure the automated checks are green.
   - Did the Dockerfile build?
   - Did the Oracle agent pass the tests?
   - Did the Nop agent fail?
   - Did the multilingual structure check pass?
3. **Review the Implementation** — Read the task files in this order:
   - `instruction.md` & `instruction_{lang}.md` — Do the localized translations ask for the exact same technical outcome without relying on poor machine-translation phrasing?
   - `environment/data/` — Are the environmental assets and files realistic and in the target native language?
   - `tests/` — Do the tests verify real behavior and logic, rather than hardcoded English terminal output?
   - `README.md` & `execution_logs/` — Did the author explain the task logic clearly? Are the 15-run calibration logs present?
   - `task.toml` — Is the `difficulty` appropriately set to easy, medium, hard, or very_hard based on the empirical pass-rate logs? Is the taxonomy category correct?

## What Makes a Good Multilingual Task?
- **Domain Focus:** Does it test text generation, transformation, validation, or rendering across languages (e.g., Encodings, Internationalization)?
- **Anti-Cheat Robustness:** Can an agent bypass the test suite without doing the work?
- **Language-Agnostic Tests:** Do the tests explicitly avoid hardcoded English strings to remain fair to agents prompted in other languages?