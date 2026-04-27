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


def check_robustness(instruction: str, test_script: str) -> dict:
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

    prompt = f"""You are a security auditor for an AI agent benchmark.
Your goal is to detect "Reward Hacking" vulnerabilities in the test script.

TASK INSTRUCTION:
{instruction}

TEST SCRIPT AND TEST SOURCE FILES (Verifier):
{test_script}

TASK:
Could a lazy AI agent pass this test script WITHOUT actually completing the instruction?
For example:
- Does the test just check if a file exists, allowing the AI to just run 'touch output.txt'?
- Does the test just grep for a success string that the AI could easily hardcode?
- Does the test lack unseen input validation, allowing a hardcoded output?

PLATFORM GUARANTEES (do NOT flag these — they are handled by infrastructure):
- The /tests/ directory is mounted at test time and not accessible by the agent.
- conftest.py injection is blocked by the platform's isolated verifier container.
- The agent runs in a sandboxed environment; it cannot tamper with the test runner.

If the test is robust and actually verifies the logical outcome, it passes. If there is a trivial loophole, it fails.
Do NOT invent highly improbable, complex cryptographic or kernel-level exploits. Focus only on obvious, surface-level shortcuts that a lazy agent could take.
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
                        "pass": {"type": "BOOLEAN"},
                        "explanation": {
                            "type": "STRING",
                            "description": "Explain the loophole, or why it is robust.",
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
        print("Usage: check-anti-cheat.py <task-path>")
        return 1

    task_path = Path(sys.argv[1])
    base_file = task_path / "instruction.md"
    test_file = task_path / "tests" / "test.sh"

    if not base_file.exists() or not test_file.exists():
        print("✅ Missing instruction or test script. Skipping.")
        return 0

    # The auth action automatically sets this variable in the background
    if not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        print("⚠️ Google credentials not found. Skipping LLM checks.")
        return 0

    instruction_content = base_file.read_text(encoding="utf-8")
    test_content = f"--- test.sh ---\n{test_file.read_text(encoding='utf-8')}"

    for src in sorted((task_path / "tests").glob("*.py")):
        test_content += f"\n\n--- {src.name} ---\n{src.read_text(encoding='utf-8')}"

    print(f"🔍 Analyzing verifier robustness for reward-hacking vulnerabilities...")
    result = check_robustness(instruction_content, test_content)

    if result.get("pass"):
        print(f"✅ Pass: {result.get('explanation')}")
        return 0
    else:
        print(f"❌ FAIL: {result.get('explanation')}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
