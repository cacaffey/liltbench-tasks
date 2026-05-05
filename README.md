# LILTBench

Most frontier models are evaluated exclusively in English, which does not reflect global real-world deployment. Our goal is to construct a challenging set of realistic tasks that evaluates agents across four difficulty tiers (easy, medium, hard, very_hard). This evaluation set focuses specifically on programs that **generate, transform, validate, or render text across languages**. Every task includes an **English (en)** anchor prompt, alongside native-language instructions and assets. 

## Contributing Tasks

We are actively looking for native-language subject-matter experts to add new tasks. See CONTRIBUTING.md for the technical guide on creating, structuring, and submitting localized tasks.
PRs that add a task follow our review automation pipeline. Automated GitHub checks run on every push to validate the environment, run the tests, and verify the multilingual file structure. Your task will be evaluated on SOTA models and be available on the public leaderboard once it passes quality control and is merged into the main branch.

## Getting Started Locally

Install Harbor, the package for evaluating and optimizing agents:

    uv tool install harbor

Install Docker: https://docs.docker.com/engine/install/

Test any task locally by running the Oracle (reference solution) agent:

    uv run harbor run -p tasks/<task-name> --agent oracle

