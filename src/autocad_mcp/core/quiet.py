"""A quiet answer: counts and handles only (#44).

On 2026-11-09 an ``autocad_sequence`` of eight ``autocad_dimension_run`` steps
answered with about 15,000 characters: every dimension's points, text position
and measurement. The chat needed the counts and the handles. ``quiet=true`` on
the long-answer tools keeps exactly that:

- numbers, true / false and short words stay: the counts, ``completed``,
  ``mode``, a ``hint`` or a ``warning``;
- ``handle``, ``handles`` and any ``..._handles`` (``new_handles`` of a copy
  or an array) stay whole, so the next call can use them;
- what failed, was refused, skipped or not found stays, its first few entries,
  so the chat knows what to fix; a list of warnings stays whole;
- every other list of objects goes, and ``left_out`` says how many of each
  there were. Their handles are kept as ``handles`` when the answer had none,
  and an object the call created keeps ``{"created": true, "handle": ...}``,
  so the gate's Keep or Discard still finds what to take back.

In a quiet sequence a help sentence (``next``, ``note``, ``tip``) is given once
(``say_once``, #332): twenty materials said twenty times how to apply one.

Pure data work: tested offline, and the same answer passed through twice
comes out the same.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

QUIET_FIELD = Field(
    description=(
        "True: answer with counts and handles only, without each object's points, sizes and "
        "measurements. For long runs and sequences, where the detail would fill the chat. "
        "What failed is still named. Default false."
    )
)

HANDLE_KEYS = ("handle", "handles")  # the gate's own names; any "..._handles" list is kept too
# Lists that say what did not go right, by a word in their name, whichever tool writes them (#332).
TROUBLE_WORDS = ("fail", "error", "refus", "skip", "missing", "unread", "unmatched", "unknown", "problem")
MOST_FAILURES = 5
# A list of plain values this short (layers made, a point) costs less than saying it was left out.
SHORT_LIST = 10
# A text answer longer than this, inside a quiet answer, is cut (an error never is).
MOST_TEXT = 300
LEFT_OUT = "left_out"
# Fields that only help the chat on: what to do next, how to see it. Nothing else is ever
# given once: a warning, a hint (why something failed) or a new field stays in every step.
HELP_KEYS = ("next", "note", "tip")
SAID_IN_STEP = "said_in_step"  # {"note": 1}: this step says the same note as step 1
# A note that begins so says how the step ended: not help.
OUTCOME_WORDS = ("nothing", "refused", "done", "outcome unknown", "error")


def quiet(result: Any) -> Any:
    """``result`` with counts and handles only. Anything but a dict comes back as it is."""
    if not isinstance(result, dict):
        return result
    kept: dict[str, Any] = {}
    own = result.get(LEFT_OUT)  # a tool may say so itself, as counts or as a sentence
    left_out: dict[str, Any] = dict(own) if isinstance(own, dict) else {"said": own} if own else {}
    gathered: list[str] = []
    for key, value in result.items():
        if key == LEFT_OUT:
            continue
        if isinstance(value, dict):
            kept[key] = quiet(value)
        elif not isinstance(value, list):
            kept[key] = value
        elif _is_handles(key):
            kept[key] = value
        elif _is_warning(key):
            kept[key] = value
        elif all(not isinstance(item, (dict, list)) for item in value) and len(value) <= SHORT_LIST:
            kept[key] = value
        elif _is_trouble(key):
            kept[key] = [quiet(item) for item in value[:MOST_FAILURES]]
            if len(value) > MOST_FAILURES:
                left_out[key] = max(left_out.get(key, 0), len(value))
        else:
            created = [_stub(item) for item in value if _was_created(item)]
            gathered.extend(_handles_in(value))
            if created:
                kept[key] = created
            # max: a second pass sees only the stubs, and must not lower the count
            left_out[key] = max(left_out.get(key, 0), len(value))
    if gathered and not any(key in kept for key in HANDLE_KEYS):
        kept["handles"] = list(dict.fromkeys(gathered))
    if left_out:
        kept[LEFT_OUT] = left_out
    return kept


def _is_handles(key: str) -> bool:
    """handle, handles, new_handles, missing_handles...: what the next call needs is never left out."""
    return key in HANDLE_KEYS or key.endswith(("_handle", "_handles"))


def _is_warning(key: str) -> bool:
    return "warn" in key.lower()


def _is_trouble(key: str) -> bool:
    """failed, skipped_detail, not_set, unmatched_rows...: what did not go right."""
    name = key.lower()
    return name.startswith("not_") or any(word in name for word in TROUBLE_WORDS)


def say_once(answer: Any, step: int, said: dict[tuple[str, str], int], args: dict[str, Any]) -> Any:
    """A step's answer in a quiet sequence, without the help sentences an earlier step already gave (#332).

    ``said`` is the sequence's own memory: each sentence and the step that gave
    it. Two sentences are the same when they differ only in a name the step
    itself gives ("Apply it with ...(material='Brass')"). A step that says of
    itself that something went wrong, or a note that says how the step ended,
    keeps every word; so does every field that is not in HELP_KEYS.
    """
    if not isinstance(answer, dict) or _had_trouble(answer):
        return answer
    kept: dict[str, Any] = {}
    earlier: dict[str, int] = {}
    for key, value in answer.items():
        if key in HELP_KEYS and isinstance(value, str) and not value.lower().startswith(OUTCOME_WORDS):
            first = said.setdefault((key, _unnamed(value, {**answer, **args})), step)
            if first != step:
                earlier[key] = first
                continue
        kept[key] = value
    if earlier:
        kept[SAID_IN_STEP] = earlier
    return kept


def trouble_in(answer: dict[str, Any]) -> dict[str, Any]:
    """The fields of an answer that warn, or say what did not go right, whole; {} when there are none."""
    return {key: value for key, value in answer.items() if value and (_is_warning(key) or _is_trouble(key))}


def _had_trouble(answer: dict[str, Any]) -> bool:
    """True when a step says of itself that something did not go right."""
    return answer.get("ok") is False or bool(answer.get("timed_out")) or bool(trouble_in(answer))


def _unnamed(sentence: str, own: dict[str, Any]) -> str:
    """The sentence with the step's own names, where it quotes them, as '<name>'."""
    for key, value in own.items():
        if isinstance(value, str) and value.strip() and value != sentence:
            sentence = sentence.replace(f"'{value.strip()}'", f"'<{key}>'")
    return sentence


def quiet_text(text: Any) -> Any:
    """A step's text answer in a quiet sequence: an error whole, anything else cut short."""
    if not isinstance(text, str) or text.startswith("Error:") or len(text) <= MOST_TEXT:
        return text
    return f"{text[:MOST_TEXT]}... ({len(text) - MOST_TEXT} more characters left out: quiet)"


def _was_created(item: Any) -> bool:
    return isinstance(item, dict) and item.get("created") is True and isinstance(item.get("handle"), str)


def _stub(item: dict[str, Any]) -> dict[str, Any]:
    return {"created": True, "handle": item["handle"]}


def _handles_in(items: list[Any]) -> list[str]:
    found: list[str] = []
    for item in items:
        if isinstance(item, dict):
            if isinstance(item.get("handle"), str) and item["handle"]:
                found.append(item["handle"])
            if isinstance(item.get("handles"), list):
                found.extend(str(h) for h in item["handles"])
    return found
