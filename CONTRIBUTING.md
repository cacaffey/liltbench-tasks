# Contributing to LILTBench

Welcome to LILTBench! This guide walks you through creating, testing, and submitting a multilingual task.

Our architecture relies on **separation of concerns**: task instructions and environment assets are localized, but the Docker environment and execution scripts remain language-agnostic.

## Task Taxonomy
Your tasks should focus on multilingual text in programming workflows. Every task must be tagged with a primary category and subcategory in `task.toml`:
- **Internationalization**: Locale-based templating (plurals, numbers, dates) or Character rendering (RTL, variants).
- **Interaction with environment**: Encodings (legacy/non-UTF-8 files) or System configuration (Unix/Linux input methods, sorting).
- **Text conversion**: Normalization (NFC/NFKC), ML/data processing (tokenization, case augmentation), or Variant conversion (script conversion).
- **Text handling**: Document search (stemming, stop words), Unicode confusion lists, or User authentication (case/diacritic insensitivity).
- **Cultural/Other**: Calendar/date conversion, etc.

If you'd like to request a new task category to further build this benchmark, please submit a PR request and we can easily add it in. 

## Difficulty Calibration (Model-Based Buckets)
Difficulty is assigned based on empirical pass rates using a standardized 15-run configuration for SOTA models upon your task being merged into the main repository. We strongly recommend testing locally during task development to ensure that your task is well-designed and unique.
- **Easy**: 13-15 passes
- **Medium**: 9-12 passes
- **Hard**: 4-8 passes
- **Very Hard**: 0-3 passes

## Task Structure
Tasks must be Terminal-Bench-2-compatible and executable with the `terminus-2` agent. You must structure your folder exactly like this:

    tasks/<task-name>/
    ├── instruction_en.md         # The English reference/anchor prompt
    ├── instruction.md         # Original non-English prompt (e.g., _de, _ko, _ja)
    ├── task.toml              # Metadata (Language, taxonomy, difficulty)
    ├── README.md              # Notes explaining the task logic to reviewers
    ├── execution_logs/        # Directory containing difficulty analysis execution logs
    ├── environment/
    │   ├── Dockerfile         # Container setup
    │   └── data/              # Realistic assets/files in the NATIVE language
    ├── solution/
    │   └── solve.sh           # Reference Oracle implementation
    └── tests/
        └── test.sh            # Language-agnostic test script

## Development Workflow

1. **Initialize your task:**
    
    harbor tasks init <task-name> --include-canary-strings -p tasks/

2. **Write Instructions:** Provide both the English anchor (`instruction.md`) and the native language translation. Ensure semantic parity. Use absolute paths (e.g., `/app/data.txt`).
3. **Configure Metadata (`task.toml`):** Set the empirical `difficulty`, `category`, and tags based on the taxonomy.
4. **Create Native Assets:** Any datasets or files the agent interacts with in `environment/data/` should be realistic and in the target native language.
5. **Write Language-Agnostic Tests:** Do not use exact terminal string matching (e.g., `assert stdout == "Success"`). Verify logic, exit codes, or created files.
6. **Execute and Log:** Run the 15 evaluation runs to determine your difficulty bucket. Save these logs in the `execution_logs/` folder.

## Test and Submit

Verify the Oracle passes and the Nop agent fails:

    harbor run -p tasks/<task-name> --agent oracle
    harbor run -p tasks/<task-name> --agent nop

Commit, push to your fork, and open a pull request. Automated CI checks will validate your Docker build, run the tests, and enforce the structure. A maintainer will review your task!