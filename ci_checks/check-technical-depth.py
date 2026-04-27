#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai"]
# ///
import os
import sys
import json
from pathlib import Path
from google import genai
from google.genai import types


def check_technical_depth(instruction: str) -> dict:
    client = genai.Client(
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

    prompt = f"""You are a technical reviewer for an advanced AI benchmark called Terminal-Bench.
This benchmark tests an AI's ability to act as an autonomous software engineer, data scientist, or ML engineer.

Read the following task instruction submitted by a contributor:

--- TASK INSTRUCTION ---
{instruction}
--- END INSTRUCTION ---

EVALUATION CRITERIA:
1. The task MUST test a practical facet of software engineering, machine learning, data science, or another STEM field.
2. It MUST NOT be purely a linguistic task, translation exercise, word game, or creative writing prompt (e.g., "translate this text", "write a poem in Korean", or "solve this word puzzle").
3. Multilingual text is allowed and encouraged as input/output data, but the core work the agent performs MUST be technical (e.g., writing a script to parse UTF-8 logs, training a multilingual NLP model, or debugging a localization library).

Evaluate the task and respond strictly in JSON.
"""

    try:
        response = client.models.generate_content(
            model="publishers/google/models/gemini-3.1-pro-preview",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                labels={"team": "terminal-bench-qc"},
                response_schema={
                    "type": "OBJECT",
                    "properties": {
                        "pass": {
                            "type": "BOOLEAN",
                            "description": "True if the task is a rigorous technical/STEM task. False if it is just a linguistic or translation task.",
                        },
                        "explanation": {
                            "type": "STRING",
                            "description": "Brief explanation of your decision (max 3 sentences).",
                        },
                    },
                    "required": ["pass", "explanation"],
                },
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        return {"pass": False, "explanation": f"API Error: {str(e)}"}


def main():
    if len(sys.argv) < 2:
        print("Usage: check-technical-depth.py <task-path>")
        return 1

    task_path = Path(sys.argv[1])
    base_file = task_path / "instruction.md"

    if not base_file.exists():
        print("✅ Missing instruction.md. Skipping.")
        return 0

    # The auth action automatically sets this variable in the background
    if not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        print("⚠️ Google credentials not found. Skipping LLM checks.")
        return 0

    instruction_content = base_file.read_text(encoding="utf-8")

    print(f"🔍 Analyzing technical depth (STEM vs Linguistic) using Gemini...")
    result = check_technical_depth(instruction_content)

    if result.get("pass"):
        print(f"✅ Pass: {result.get('explanation')}")
        return 0
    else:
        print(f"❌ FAIL: {result.get('explanation')}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
