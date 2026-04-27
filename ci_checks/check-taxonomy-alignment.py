#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-genai", "tomli"]
# ///
import os
import sys
import json
from pathlib import Path
import tomli
from google import genai
from google.genai import types


def check_taxonomy(
    instruction: str,
    readme: str,
    category: str,
    subcategory: str,
    difficulty: str,
    difficulty_explanation: str,
    pass_string: str,
) -> dict:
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

    prompt = f"""You are a strict technical reviewer for a multilingual AI benchmark.
The benchmark focuses on programs that generate, transform, validate, or render text.

A contributor submitted a task with the following metadata:
- Claimed Category: {category}
- Claimed Subcategory: {subcategory}
- Claimed Difficulty: {difficulty}
- Difficulty Explanation: {difficulty_explanation}
- Claimed Pass Rate: {pass_string}

CATEGORIES and SUBCATEGORIES:
* Internationalization:
 - Locale-based templating: Adapting displayed text to fit language or country specific standards. In English, this is usually basic string interpolation, but this can be much more involved in other languages. See Unicode CLDR charts. (e.g., Plurals, numbers, suffixes, date formats, Korean 만 (man)/Indic लाख (lakh) numbering systems)
 - Character rendering: Ensuring correct display of non-Latin scripts, esp. right-to-left scripts or those with multiple display variants for a single Unicode character. (e.g., RTL, Arabic character shaping, Simplified vs. Traditional Chinese variant selection, Cyrillic lowercase)
* Interaction with environment:
 - Encodings: Any coding problem that interacts with non-UTF-8 text, when embedded within a realistic cultural scenario (in some countries it’s still quite common to run into non-UTF-8 text, in others less so). (e.g., Non-Unicode/legacy file encodings, conversion)
 - System configuration: Helping the user debug their machine’s configuration for compatibility with their language, Unix/Linux only. (e.g., Chinese/Japanese/Korean input method debugging, RTL integration into shell tools, locale-correct sorting in Bash)
* Text conversion:
 - Normalization: Converting text to a canonical form, accounting for the multiple possible Unicode representations of the same visual character and recovering any text corrupted by improper encoding handling. (e.g., NFC/NFKC normalization for proper string comparison, mojibake correction)
 - Machine learning and data processing tasks: Any transformations or augmentations for cleaning and extending text training data prior to training language models, as well as dataset manipulation. (e.g., Case augmentation, normalization, multilingually-balanced tokenizer training)
 - Variant conversion: Certain languages use multiple scripts that support deterministic conversion, allowing content to be written once, but viewed in either script. Other languages have undergone orthographic reforms that can be deterministically applied. (e.g., Language-specific script conversion, German spelling reform)
* Text handling:
 - Document search: Implementing reasonable improvements to a document search beyond exact string match, esp. important for agglutinative- synthetic languages, where compound words often mutate the base form. (e.g., Word stemming, normalization, stop word removal for search in Finnish, Turkish)
 - Unicode confusion lists: Disallowing visually similar looking characters is a common anti-spam technique, but must be applied in reverse if non-Latin script text is the default, i.e., in Cyrillic-first applications. (e.g., Prevent character confusion attacks in user input)
 - User authentification: Processing user account creation and login attempts. Applications often assume usernames are case-insensitive, and both usernames and passwords with diacritics can have different Unicode representations depending on input method. (e.g., Case insensitive and normalized username comparison, password normalization comparison)
* Cultural and Other:
 - Calendar/date conversion: Integrating alternate calendar systems into an application, as necessary for culture-specific use cases. (e.g., Lunar calendar, Hijri vs. Umm al-Qura vs. Georgian calendar, holiday calculation)
 - Other: Language and culture specific tasks that we are not a priori aware of, due to not being embedded in the target culture.

TASK INSTRUCTION:
{instruction}

TASK README (may contain additional context about the core challenge):
{readme}

TASK:
1. Verify if the instruction genuinely aligns with the claimed category (Internationalization, Interaction with environment, Text conversion, Text handling, or Cultural and Other).
2. Verify if the instruction genuinely aligns with the claimed subcategory.
3. If the task has nothing to do with multilingual text programming or the claimed category, fail it.
4. Verify if the claimed difficulty is reasonable for the requested technical work. Do not overcomplicate the decision and give the author the benefit of the doubt if their claimed difficulty level is mostly correct. Use their "Difficulty Explanation" and the "Pass Rate" to judge if their reasoning and pass rate value is correct for the claimed Difficulty. The valid difficulty levels are easy (13-15 passses out of 15), medium (9-12 passes out of 15) , hard (4-8 passed out of 15), and very hard (0-3 passes out of 15).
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
                            "description": "Brief explanation of why it matches or fails.",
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
        print("Usage: check-taxonomy-alignment.py <task-path>")
        return 1

    task_path = Path(sys.argv[1])
    base_file = task_path / "instruction.md"
    toml_file = task_path / "task.toml"

    if not base_file.exists() or not toml_file.exists():
        print("✅ Missing instruction.md or task.toml. Skipping.")
        return 0

    # The auth action automatically sets this variable in the background
    if not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        print("⚠️ Google credentials not found. Skipping LLM checks.")
        return 0

    instruction_content = base_file.read_text(encoding="utf-8")

    readme_file = task_path / "README.md"
    readme_content = (
        readme_file.read_text(encoding="utf-8")
        if readme_file.exists()
        else "(no README provided)"
    )

    with open(toml_file, "rb") as f:
        toml_data = tomli.load(f)

    metadata = toml_data.get("metadata", {})
    category = metadata.get("category", "Unknown")
    subcategory = metadata.get("subcategory", "Unknown")
    difficulty = metadata.get("difficulty", "Unknown")
    difficulty_explanation = metadata.get("difficulty_explanation", "None provided ")
    pass_string = metadata.get("pass_string", "None provided")

    print(f"🔍 Analyzing taxonomy alignment (Category: {category}) using Gemini...")
    result = check_taxonomy(
        instruction_content,
        readme_content,
        category,
        subcategory,
        difficulty,
        difficulty_explanation,
        pass_string,
    )

    if result.get("pass"):
        print(f"✅ Pass: {result.get('explanation')}")
        return 0
    else:
        print(f"❌ FAIL: {result.get('explanation')}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
