#!/usr/bin/env python3
"""
Persist evaluation results to history.json on the evaluation branch.

Two modes:
  python3 persist.py                    # Build run_summary.json from checkpoint files
  python3 persist.py merge-history history.json run_summary.json  # Merge into history
"""

import os
import sys
import json
import glob
from collections import defaultdict

import tomllib  # Python 3.11+


def read_task_metadata(task_name):
    """Read category and other metadata from task.toml."""
    toml_path = os.path.join("tasks", task_name, "task.toml")
    if not os.path.exists(toml_path):
        return {}
    with open(toml_path, "rb") as f:
        data = tomllib.load(f)
    meta = data.get("metadata", {})
    return {
        "category": meta.get("category", ""),
        "subcategory": meta.get("subcategory", ""),
        "language": meta.get("language", ""),
        "difficulty": meta.get("difficulty", ""),
        "author_name": meta.get("author_name", ""),
    }


def build_summary():
    """Build run_summary.json from individual checkpoint files."""
    results_dir = os.environ.get("RESULTS_DIR", "all_results")
    persist_dir = os.environ.get("PERSIST_DIR", "eval_output")
    iterations = os.environ.get("ITERATIONS", "15")
    run_id = os.environ.get("GITHUB_RUN_ID", "unknown")
    run_number = os.environ.get("GITHUB_RUN_NUMBER", "0")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")

    os.makedirs(persist_dir, exist_ok=True)
    os.makedirs(os.path.join(persist_dir, "runs", run_id, "checkpoints"), exist_ok=True)

    files = glob.glob(os.path.join(results_dir, "*.json"))
    if not files:
        print(f"No results found in {results_dir}/", file=sys.stderr)
        sys.exit(1)

    # Aggregate per task per model
    agg = defaultdict(
        lambda: defaultdict(
            lambda: {
                "passes": 0,
                "total": 0,
                "rewards": [],
                "en_passes": 0,
                "en_total": 0,
                "en_rewards": [],
            }
        )
    )
    models = set()
    tasks = set()

    for filepath in files:
        try:
            with open(filepath) as f:
                run = json.load(f)

            t = run["task"]
            m = run["model"]
            models.add(m)
            tasks.add(t)

            # Copy checkpoint to persist dir
            fname = os.path.basename(filepath)
            dest = os.path.join(persist_dir, "runs", run_id, "checkpoints", fname)
            with open(dest, "w") as f:
                json.dump(run, f, indent=2)

            # Native language results
            if "instruction.md" in run:
                nat = run["instruction.md"]
                agg[t][m]["total"] += 1
                agg[t][m]["rewards"].append(nat.get("reward", 0.0))
                if nat.get("passed"):
                    agg[t][m]["passes"] += 1

                # English results
                if "instruction_en.md" in run:
                    en = run["instruction_en.md"]
                    agg[t][m]["en_total"] += 1
                    agg[t][m]["en_rewards"].append(en.get("reward", 0.0))
                    if en.get("passed"):
                        agg[t][m]["en_passes"] += 1
            else:
                # Legacy single-result format
                agg[t][m]["total"] += 1
                agg[t][m]["rewards"].append(run.get("reward", 0.0))
                if run.get("passed"):
                    agg[t][m]["passes"] += 1

        except Exception as e:
            print(f"WARN: Error processing {filepath}: {e}", file=sys.stderr)

    # Build summary
    results = {}
    for task in sorted(tasks):
        results[task] = {}
        for model in sorted(models):
            s = agg[task][model]
            if s["total"] == 0:
                continue

            entry = {
                "passes": s["passes"],
                "total": s["total"],
                "pass_rate": (
                    round(s["passes"] / s["total"] * 100, 1) if s["total"] else 0
                ),
                "mean_reward": (
                    round(sum(s["rewards"]) / len(s["rewards"]), 4)
                    if s["rewards"]
                    else 0
                ),
            }

            # Add English baseline if available
            if s["en_total"] > 0:
                entry["en_passes"] = s["en_passes"]
                entry["en_total"] = s["en_total"]
                entry["en_pass_rate"] = round(s["en_passes"] / s["en_total"] * 100, 1)
                entry["en_mean_reward"] = (
                    round(sum(s["en_rewards"]) / len(s["en_rewards"]), 4)
                    if s["en_rewards"]
                    else 0
                )
                entry["delta"] = round(entry["pass_rate"] - entry["en_pass_rate"], 1)

            results[task][model] = entry

    # Build task metadata
    task_metadata = {}
    for task in sorted(tasks):
        task_metadata[task] = read_task_metadata(task)

    summary = {
        "run_id": run_id,
        "run_number": int(run_number),
        "run_url": f"{server}/{repo}/actions/runs/{run_id}",
        "iterations_configured": int(iterations),
        "models": sorted(models),
        "tasks": sorted(tasks),
        "task_metadata": task_metadata,
        "results": results,
    }
    summary_path = os.path.join(persist_dir, "run_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(
        f"Summary written to {summary_path}: {len(tasks)} tasks, {len(models)} models",
        file=sys.stderr,
    )


def merge_history(history_path, summary_path):
    """Merge a run summary into the cumulative history.json."""
    # Load existing history or create new
    if os.path.exists(history_path):
        with open(history_path) as f:
            history = json.load(f)
    else:
        history = {"schema_version": "2.0", "runs": []}

    # Load new summary
    with open(summary_path) as f:
        summary = json.load(f)

    # Append the run
    history["runs"].append(summary)

    # Write back
    with open(history_path, "w") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

    print(
        f"Merged run {summary.get('run_id')} into {history_path}. Total runs: {len(history['runs'])}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "merge-history":
        merge_history(sys.argv[2], sys.argv[3])
    else:
        build_summary()
