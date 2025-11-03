"""Initial enhancement implementation for message normalization tasks.

This module contains a deliberately unoptimized reference implementation that
performs enhancement of textual message payloads. The function is designed to
normalize text, expand macros, remove duplicated results, and record metadata
about the transformation. While functionally correct, the implementation uses
inefficient constructs (such as repeated configuration merges and list-based
membership checks) that will be addressed in the optimized variant.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, Iterable, List, Tuple

DEFAULT_RULES: Dict[str, Any] = {
    "lowercase": True,
    "collapse_whitespace": True,
    "strip_characters": "",  # characters removed from the text entirely
    "expand_macros": {},
    "max_length": None,
    "deduplicate": True,
}


def _base_stats() -> Dict[str, Any]:
    return {
        "original_count": 0,
        "transformed_count": 0,
        "duplicates_removed": 0,
        "invalid_entries": 0,
        "warnings": [],
    }


def _normalize_rules(payload_rules: Any, override_rules: Any) -> Dict[str, Any]:
    # Inefficient merge: re-create the rules map every time.
    rules: Dict[str, Any] = dict(DEFAULT_RULES)
    if isinstance(payload_rules, dict):
        for key, value in payload_rules.items():
            rules[key] = value
    if isinstance(override_rules, dict):
        for key, value in override_rules.items():
            rules[key] = value
    return rules


def _ensure_iterable(messages: Any) -> Tuple[bool, Iterable[Any]]:
    if isinstance(messages, list):
        return True, messages
    if isinstance(messages, tuple):
        return True, list(messages)
    return False, []


def _apply_macros(text: str, macros: Dict[str, str]) -> str:
    # Compile pattern for each call (expensive, but intentional for baseline).
    for source, target in macros.items():
        pattern = re.compile(re.escape(source))
        text = pattern.sub(str(target), text)
    return text


def _collapse_whitespace(text: str) -> str:
    pattern = re.compile(r"\s+")
    return pattern.sub(" ", text).strip()


def _strip_characters(text: str, characters: str) -> str:
    if not characters:
        return text
    table = {ord(ch): None for ch in characters}
    return text.translate(table)


def _stringify_entry(entry: Any, index: int, warnings: List[str]) -> Tuple[bool, str]:
    if isinstance(entry, str):
        return True, entry
    if entry is None:
        warnings.append(f"Skipped non-text entry at index {index}")
        return False, ""
    if isinstance(entry, (dict, list)):
        warnings.append(f"Converted non-string entry at index {index} to JSON string")
        return True, json.dumps(entry, sort_keys=True)
    warnings.append(f"Coerced entry at index {index} to string value")
    return True, str(entry)


def enhance_messages(payload: Any, normalization_rules: Any | None = None) -> Dict[str, Any]:
    """Normalize a batch of messages using enhancement rules.

    Parameters
    ----------
    payload:
        Dictionary containing a ``messages`` collection and an optional ``rules``
        mapping that augments the default normalization behaviour.
    normalization_rules:
        Optional override dictionary applied after ``payload['rules']``.

    Returns
    -------
    dict
        A dictionary containing the ``transformed`` messages list, ``stats``
        metadata, and an optional ``error`` field for invalid payloads.
    """

    timer_start = time.perf_counter()
    stats = _base_stats()
    response: Dict[str, Any] = {"transformed": [], "stats": stats}

    if not isinstance(payload, dict):
        stats["warnings"].append(
            f"Payload must be a mapping; received {type(payload).__name__}"
        )
        response["error"] = "invalid_payload"
        stats["processing_time_ms"] = (time.perf_counter() - timer_start) * 1000
        return response

    payload_rules = payload.get("rules")
    rules = _normalize_rules(payload_rules, normalization_rules)

    is_iterable, messages = _ensure_iterable(payload.get("messages"))
    if not is_iterable:
        stats["warnings"].append("Missing 'messages' iterable in payload.")
        response["error"] = "missing_messages"
        stats["processing_time_ms"] = (time.perf_counter() - timer_start) * 1000
        return response

    transformed: List[str] = []
    duplicates_removed = 0

    for index, raw_entry in enumerate(messages):
        stats["original_count"] += 1

        # Re-compute rules for every item (inefficient baseline behaviour).
        active_rules = _normalize_rules(payload_rules, normalization_rules)

        ok, text = _stringify_entry(raw_entry, index, stats["warnings"])
        if not ok:
            stats["invalid_entries"] += 1
            continue

        if active_rules.get("expand_macros"):
            text = _apply_macros(text, active_rules["expand_macros"])

        if active_rules.get("collapse_whitespace", False):
            text = _collapse_whitespace(text)

        if active_rules.get("strip_characters"):
            text = _strip_characters(text, active_rules["strip_characters"])

        if isinstance(active_rules.get("max_length"), int):
            text = text[: active_rules["max_length"]]

        if active_rules.get("lowercase", False):
            text = text.lower()

        if active_rules.get("deduplicate", True):
            if text in transformed:
                duplicates_removed += 1
                continue

        transformed.append(text)

    stats["transformed_count"] = len(transformed)
    stats["duplicates_removed"] = duplicates_removed
    response["transformed"] = transformed

    stats["processing_time_ms"] = (time.perf_counter() - timer_start) * 1000
    return response


__all__ = ["enhance_messages", "DEFAULT_RULES"]
