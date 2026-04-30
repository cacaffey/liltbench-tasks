#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["google-genai"]
# ///
import os
import sys
import json
import tomllib
from pathlib import Path
from google import genai
from google.genai import types


def check_translation(base_text: str, lang_text: str, lang_code: str) -> dict:
    # The SDK automatically finds the credentials from the google-github-actions/auth step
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

    prompt = f"""You are a strict QA reviewer for a multilingual AI benchmark.
You are given an English base prompt and a localized prompt (Target language code: {lang_code}).
Verify two things:
1. SEMANTIC PARITY: The translated prompt must ask for the EXACT same technical outcome, constraints, and files as the English prompt. It must not be artificially easier or harder. Allow for linguistic/cultural implicatures.
2. TRANSLATION QUALITY: The translation must read naturally to a native speaker. Flag obvious "machine translation artifacts".

--- ENGLISH BASE ---
{base_text}

--- LOCALIZED TRANSLATION ---
{lang_text}
"""

    try:
        # We use gemini-3-flash-preview, which is the current standard for fast text tasks
        response = client.models.generate_content(
            model="publishers/google/models/gemini-3.1-pro-preview",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                labels={"team": "liltbench-qc"},
                # The new SDK natively enforces JSON structures using response_schema
                response_schema={
                    "type": "OBJECT",
                    "properties": {
                        "pass": {
                            "type": "BOOLEAN",
                            "description": "True if the translation has exact semantic parity and reads naturally.",
                        },
                        "explanation": {
                            "type": "STRING",
                            "description": "Brief explanation of why it passed or failed (max 3 sentences).",
                        },
                    },
                    "required": ["pass", "explanation"],
                },
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        return {"pass": False, "explanation": f"API or JSON parsing error: {str(e)}"}


def main():
    if len(sys.argv) < 2:
        print("Usage: check-translation-parity.py <task-path>")
        return 1

    task_path = Path(sys.argv[1])
    base_file = task_path / "instruction_en.md"
    lang_file = task_path / "instruction.md"

    if not base_file.exists():
        print(
            "❌ Missing English instruction (instruction_en.md). Cannot verify translations."
        )
        return 1

    if not lang_file.exists():
        print(
            "❌ Missing native instruction (instruction.md). Cannot verify translations."
        )
        return 1

    task_toml = task_path / "task.toml"
    if not task_toml.exists():
        print("❌ Missing task.toml. Cannot determine target language.")
        return 1
    with task_toml.open("rb") as f:
        task_data = tomllib.load(f)
    lang_code = (task_data.get("metadata") or {}).get("language")
    if not lang_code:
        print(
            "❌ task.toml [metadata] language is missing. Cannot verify translations."
        )
        return 1

    # The auth action automatically sets this variable in the background
    if not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        print("⚠️ Google credentials not found. Skipping LLM checks.")
        return 0

    base_content = base_file.read_text(encoding="utf-8")
    failed = False

    lang_content = lang_file.read_text(encoding="utf-8")

    print(f"🔍 Analyzing {lang_file.name} vs English instruction_en.md using Gemini...")
    result = check_translation(base_content, lang_content, lang_code)

    if result.get("pass"):
        print(f"✅ Pass ({lang_file.name}): {result.get('explanation')}")
    else:
        print(f"❌ FAIL ({lang_file.name}): {result.get('explanation')}")
        failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
