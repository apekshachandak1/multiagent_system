"""
agents/utils.py
Shared helpers for all agents.

FIXES:
- More robust JSON extraction using brace-depth tracking (not greedy regex)
- Properly handles newlines/tabs inside JSON string values
- Removes trailing commas (common LLM mistake)
"""

import json
import re


def _extract_json_object(text: str) -> str | None:
    """
    Extract the first complete {...} block by tracking brace depth.
    More reliable than greedy regex for nested/multiline objects.
    """
    start = text.find("{")
    if start == -1:
        return None

    depth = 0
    in_string = False
    escape_next = False

    for i, ch in enumerate(text[start:], start=start):
        if escape_next:
            escape_next = False
            continue
        if ch == "\\" and in_string:
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start: i + 1]
    return None


def _sanitize_json_string(raw: str) -> str:
    """
    Fix common LLM JSON issues:
    - Literal newlines/tabs inside string values → escaped versions
    - Trailing commas before } or ]
    """
    result = []
    in_string = False
    escape_next = False

    for ch in raw:
        if escape_next:
            result.append(ch)
            escape_next = False
            continue
        if ch == "\\" and in_string:
            result.append(ch)
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            result.append(ch)
            continue
        if in_string and ch == "\n":
            result.append("\\n")
            continue
        if in_string and ch == "\r":
            result.append("\\r")
            continue
        if in_string and ch == "\t":
            result.append("\\t")
            continue
        result.append(ch)

    sanitized = "".join(result)
    # Remove trailing commas before closing brace/bracket
    sanitized = re.sub(r",\s*([}\]])", r"\1", sanitized)
    return sanitized


def parse_json(raw: str) -> dict:
    """
    Robustly extract a JSON object from LLM output.
    Handles markdown fences, extra text, control chars, trailing commas.
    """
    if not raw or not raw.strip():
        raise ValueError("Empty response from LLM")

    # Step 1: Strip markdown fences
    if "```" in raw:
        parts = raw.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            if part.startswith("{"):
                raw = part
                break

    raw = raw.strip()

    # Step 2: Try direct parse
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # Step 3: Brace-depth extraction
    candidate = _extract_json_object(raw)
    if candidate:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass
        try:
            return json.loads(_sanitize_json_string(candidate))
        except json.JSONDecodeError:
            pass

    # Step 4: Remove control chars and retry
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", raw)
    candidate = _extract_json_object(cleaned)
    if candidate:
        try:
            return json.loads(_sanitize_json_string(candidate))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not parse JSON from LLM response:\n{raw[:400]}")
