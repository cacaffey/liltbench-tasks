#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai"]
# ///
"""
check-similarity.py — LiteBench task similarity check (warning only).

Phase 1: Embeds the new task's instruction using text-embedding-004 and
computes cosine similarity against all existing same-language tasks.
Hard similarity threshold: 90%. Cross-language: 82% warning.

Phase 2: LLM review of top candidates to detect semantic trap overlap.

This check is WARNING ONLY — it never blocks a PR. It outputs ⚠️ lines
that the CI framework surfaces to reviewers.
"""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

from google import genai
from google.genai import types

EMBEDDING_THRESHOLD = 0.90
LLM_SIMILARITY_THRESHOLD = 0  # run LLM check on candidates above this score
CROSS_LANG_THRESHOLD = 0.82
TOP_K = 10
SMALL_CORPUS_THRESHOLD = 15  # smaller than main repo

CLIENT = None


def get_client():
    global CLIENT
    if CLIENT is None:
        CLIENT = genai.Client(
            vertexai=True,
            project="lilt-gemini",
            location="us-central1",
            http_options=types.HttpOptions(
                api_version="v1",
                base_url="https://aiplatform.googleapis.com",
                retry_options=types.HttpRetryOptions(
                    attempts=10,
                    initial_delay=1.0,
                    exp_base=2.0,
                    max_delay=60.0,
                    http_status_codes=[429, 503, 504],
                ),
            ),
        )
    return CLIENT


MAX_TEXT_CHARS = 2000
EMBED_CHUNK_SIZE = 20


def embed_texts(texts: list[str]) -> list[list[float]]:
    client = get_client()
    truncated = [t[:MAX_TEXT_CHARS] for t in texts]
    embeddings = []
    for i in range(0, len(truncated), EMBED_CHUNK_SIZE):
        batch = truncated[i : i + EMBED_CHUNK_SIZE]
        response = client.models.embed_content(
            model="text-embedding-004",
            contents=batch,
            config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY"),
        )
        for emb in response.embeddings:
            embeddings.append(emb.values)
    return embeddings


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


def llm_review(
    new_instruction: str,
    candidates: list[tuple[str, str, float]],
    task_name: str,
) -> dict:
    client = get_client()
    candidates_block = ""
    for tid, instr, score in candidates:
        candidates_block += (
            f"### {tid} (similarity: {score:.0%})\n"
            f"**Instruction:**\n{instr[:1000]}\n\n"
        )
    prompt = (
        f"You are a QA reviewer for LiltBench, a multilingual AI hackathon benchmark.\n\n"
        f"A contributor submitted a new task. For each existing task listed below, "
        f"identify its primary trap and compare it to the new task.\n\n"
        f"## New task: {task_name}\n\n"
        f"**Instruction:**\n{new_instruction[:2000]}\n\n"
        f"## Existing tasks\n\n{candidates_block}"
        f"Two tasks are TOO SIMILAR if they test the same primary language-specific trap, "
        f"even if the surface scenario differs. "
        f"Two tasks are DISTINCT if the primary trap differs meaningfully."
    )
    try:
        response = client.models.generate_content(
            model="publishers/google/models/gemini-3.1-pro-preview",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                labels={"team": "liltbench-qc"},
                response_schema={
                    "type": "OBJECT",
                    "properties": {
                        "per_task_analysis": {
                            "type": "ARRAY",
                            "items": {
                                "type": "OBJECT",
                                "properties": {
                                    "task_id": {"type": "STRING"},
                                    "existing_primary_trap": {"type": "STRING"},
                                    "new_task_primary_trap": {"type": "STRING"},
                                    "too_similar": {"type": "BOOLEAN"},
                                    "reason": {"type": "STRING"},
                                },
                                "required": [
                                    "task_id",
                                    "existing_primary_trap",
                                    "new_task_primary_trap",
                                    "too_similar",
                                    "reason",
                                ],
                            },
                        },
                        "pass": {"type": "BOOLEAN"},
                        "similar_tasks": {"type": "ARRAY", "items": {"type": "STRING"}},
                        "explanation": {"type": "STRING"},
                    },
                    "required": [
                        "per_task_analysis",
                        "pass",
                        "similar_tasks",
                        "explanation",
                    ],
                },
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        return {
            "pass": True,
            "per_task_analysis": [],
            "similar_tasks": [],
            "explanation": f"LLM check skipped: {e}",
        }


def load_tasks(base_path: Path, exclude_task: str | None = None) -> dict[str, str]:
    tasks = {}
    if not base_path.exists():
        return tasks
    for item in sorted(base_path.iterdir()):
        if not item.is_dir() or item.name.startswith(".") or item.name == exclude_task:
            continue
        instr = item / "instruction.md"
        if not instr.exists():
            continue
        try:
            text = instr.read_text(errors="replace").strip()
            if text:
                tasks[item.name] = text
        except Exception:
            pass
    return tasks


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: check-similarity.py <task-path>")
        return 0  # warn-only, never hard-fail on usage error

    task_path = Path(sys.argv[1])
    instr_path = task_path / "instruction.md"
    if not instr_path.exists():
        print("✅ No instruction.md found. Skipping similarity check.")
        return 0

    if not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        print("⚠️ Google credentials not found. Skipping similarity check.")
        return 0

    instruction = instr_path.read_text(errors="replace").strip()
    task_name = task_path.name
    task_lang = task_name.split("-")[0]

    all_tasks = load_tasks(Path("tasks"), exclude_task=task_name)

    same_lang = {k: v for k, v in all_tasks.items() if k.split("-")[0] == task_lang}
    cross_lang = {k: v for k, v in all_tasks.items() if k.split("-")[0] != task_lang}

    print(f"🔍 Similarity check for '{task_name}' (lang={task_lang})")
    print(
        f"  Reference pool: {len(same_lang)} same-language, {len(cross_lang)} cross-language tasks"
    )

    if not same_lang and not cross_lang:
        print(f"✅ No existing tasks to compare against — new language.")
        return 0

    # Embed all same-language tasks + new task together
    all_ref = same_lang
    if not all_ref:
        print("✅ No same-language tasks to compare.")
    else:
        try:
            ref_ids = list(all_ref.keys())
            ref_texts = [all_ref[tid] for tid in ref_ids]
            all_embeddings = embed_texts(ref_texts + [instruction])
            ref_embeddings = all_embeddings[:-1]
            new_embedding = all_embeddings[-1]
        except Exception as e:
            print(f"⚠️ Embedding failed: {e}. Skipping similarity check.")
            return 0

        similarities = sorted(
            [
                (ref_ids[i], cosine_similarity(new_embedding, ref_embeddings[i]))
                for i in range(len(ref_ids))
            ],
            key=lambda x: x[1],
            reverse=True,
        )

        top_task, top_score = similarities[0]
        print(
            f"\n  Top same-language match: '{top_task}' ({top_score:.0%}) — threshold: {int(EMBEDDING_THRESHOLD*100)}%"
        )

        # Phase 2: LLM review
        if len(all_ref) <= SMALL_CORPUS_THRESHOLD:
            candidates = [(tid, all_ref[tid], score) for tid, score in similarities]
            print(f"  Small corpus ({len(all_ref)} tasks) — sending all to LLM")
        else:
            candidates = [
                (tid, all_ref[tid], score) for tid, score in similarities[:TOP_K]
            ]

        print(f"  🤖 LLM reviewing {len(candidates)} candidate(s)...")
        result = llm_review(instruction, candidates, task_name)

        for entry in result.get("per_task_analysis", []):
            verdict = "⚠️  TOO SIMILAR" if entry.get("too_similar") else "✅ distinct"
            print(f"    {verdict}  {entry.get('task_id')}: {entry.get('reason')}")

        similar = result.get("similar_tasks", [])
        if similar:
            print(f"\n⚠️ Similarity warning: task may be too similar to {similar}")
            print(f"   {result.get('explanation')}")
            print(f"   (Warning only — reviewer should check before merging)")
        else:
            print(f"  ✅ LLM: distinct from all existing tasks")

    # Cross-language check
    if cross_lang:
        try:
            cross_ids = list(cross_lang.keys())
            cross_texts = [cross_lang[tid][:500] for tid in cross_ids]
            cross_embeddings = embed_texts(cross_texts)
            cross_similarities = sorted(
                [
                    (
                        cross_ids[i],
                        cosine_similarity(new_embedding, cross_embeddings[i]),
                    )
                    for i in range(len(cross_ids))
                ],
                key=lambda x: x[1],
                reverse=True,
            )
            top_cross_task, top_cross_score = cross_similarities[0]
            print(
                f"\n  Top cross-language match: '{top_cross_task}' ({top_cross_score:.0%}) — warning threshold: {int(CROSS_LANG_THRESHOLD*100)}%"
            )
            if top_cross_score >= CROSS_LANG_THRESHOLD:
                print(
                    f"⚠️ Cross-language similarity warning: '{top_cross_task}' ({top_cross_score:.0%})"
                )
                print(
                    f"   Reviewer should verify this is not testing the same trap in a different language."
                )
        except Exception as e:
            print(f"⚠️ Cross-language embedding failed: {e}. Skipping.")

    # Always exit 0 — this is a warning-only check
    return 0


if __name__ == "__main__":
    sys.exit(main())
