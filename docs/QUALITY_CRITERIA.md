# Quality Criteria: What makes a good task?

## Language-specific

The key differentiator between the tasks LILTBench is meant for and those in the public Terminal-Bench datasets is
language-specificity. The vast majority of programming and computer tasks that a English speaker and a French speaker
face are the same, but there are a few that are not. These are the tasks we're targeting.

If your proposed task is something a monolingual English speaker could also have proposed, it's probably not a good fit.

Ways to find language-specific tasks:
  - Think of language or cultural requirements that your native language has that English doesn't
  - Think of bugs or edge cases you've run into while using software in your language or while developing software in
    your language
  - Think of tasks where an LLM might have a strong bias towards a default answer that only works in English
  - Read through the taxonomy of issues to find categories that could apply

## Diversity

We want to ensure we have a wide range of tasks within each language, and across languages. If your task is simply a
translation of a task we've already created, we will not be able to accept it. Perhaps there are other aspects you can
add to differentiate it or show that it's fundamentally a different skill for LLMs?

Not all languages will have language-specific tasks in all areas, because of the varying cultural and linguistic overlaps with
English. If your language doesn't have anything in a given category, that's fine, and it'd be worth discussing in the
Slack channel so the whole team can have a chance to discuss and understand.

## Ambiguity vs. natural assumptions

Assumptions and ambiguity are two different things. Many tasks will have some assumptions that are not explicitly
stated, but that would be immediately obvious and unambiguous for any native speaker with sufficient
programming/computer experience.

For example, a regex to match words in German should obviously handle the letters `ÄäÖöÜüẞß` and most likely other
diacritics as well. As long as the task is clearly dealing with German text, this is a natural assumption, and does not
need to be explained to the LLM.

On the other hand, if there are multiple valid interpretations of the task that an experience programmer and native
speaker would not be able to resolve, that's an ambiguity that needs to be clarified in the prompt. For instance, there
are several valid methods of transliterating Russian text into the Latin alphabet. If a task requires Russian
transliteration, it *either* needs to ensure that any valid transliteration is accepted by its verifier script (or that
the verifier script doesn't rely on a specific transliteration) *or* it needs to specify which transliteration method
should be used.

Out of the two, the first would be preferable, as it's closer to how real humans prompt LLMs (they don't usually care
which transliteration system is used, as long as it's consistent and correct). However, the second is also acceptable.

## Objectivity

The task should have a clear right answer that can be objectively verified. If there are multiple valid answers, the
verifier script needs to be able to accept all of them.

If a task is open-ended or subjective, but you can still create a clear, deterministic verifier script that can evaluate
the quality of its answers, that is acceptable, but you and the reviewer should be very careful to ensure all possible
edge cases are handled. One great way of doing this is actually running it through multiple models and manually
inspecting the outputs.

## English prompt

In this project, we ask that you create all tasks and write all prompts in your native language first. After you've
developed a task, we then ask you to create an English version. This might not be a direct translation, but should
instead be the prompt you (as a native speaker of your language) would type in English to accomplish the same task.

This differs from a translation:
  - You may need extra words to explain a concept that has a simple name in your language but not in English (or you
    might leave it in your native langauge, e.g., "I need the interface to support using the correct 量词 for each
    noun when count is >1")
  - You may need to specify what language the input and output should be in, if it's not obvious from the prompt (e.g.,
    "Keep the chart labels in Arabic")

This may make the task easier or harder for the LLM, but try to aim for realism instead of precisely matching the
difficulty of the original prompt. We want a dataset that measures how non-English speakers actually use LLMs (both
in English or their native language) for their language-specific needs, not an artificial dataset of perfectly matched
English/non-English pairs.
