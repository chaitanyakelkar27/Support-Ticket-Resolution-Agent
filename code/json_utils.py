"""
json_utils.py — Tolerant extraction of a JSON object from LLM output.
"""
import json
from typing import Any, Dict


def parse_json_object(raw_text: str) -> Dict[str, Any]:
    """
    Parse the first-{ to last-} span of raw_text as a JSON object.

    Handles markdown fences and stray prose around the JSON.
    Raises json.JSONDecodeError if no valid object is found, and
    ValueError if the parsed value is not an object.
    """
    start = raw_text.find("{")
    end = raw_text.rfind("}")
    if start == -1 or end <= start:
        raise json.JSONDecodeError("No JSON object found", raw_text, 0)
    data = json.loads(raw_text[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("JSON value is not an object")
    return data
