"""Optimized enhancement implementation for message normalization tasks."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

DEFAULT_RULES: Dict[str, Any] = {
    "lowercase": True,
    "collapse_whitespace": True,
    "strip_characters": "",
    "expand_macros": {},
    "max_length": None,
    "deduplicate": True,
}


@dataclass(frozen=True)
class PreparedRules:
    lowercase: bool
    collapse_pattern: Optional[re.Pattern[str]]
    strip_table: Optional[Dict[int, None]]
    macros: Tuple[Tuple[re.Pattern[str], str], ...]
    max_length: Optional[int]
    deduplicate: bool

    @classmethod
    def build(cls, base_rules: Dict[str, Any]) -> "PreparedRules":
        collapse_pattern = re.compile(r"\s+") if base_rules.get("collapse_whitespace") else None
        strip_table = (
            {ord(ch): None for ch in base_rules.get("strip_characters", "")}
            if base_rules.get("strip_characters")
            else None
        )
        macros: List[Tuple[re.Pattern[str], str]] = []
        for source, target in (base_rules.get("expand_macros") or {}).items():
            macros.append((re.compile(re.escape(source)), str(target)))
        max_length = base_rules.get("max_length")
        if not isinstance(max_length, int):
            max_length = None
        return cls(
            lowercase=bool(base_rules.get("lowercase")),
            collapse_pattern=collapse_pattern,
            strip_table=strip_table,
            macros=tuple(macros),
            max_length=max_length,
            deduplicate=bool(base_rules.get("deduplicate", True)),
        )


def _base_stats() -> Dict[str, Any]:
    return {
        "original_count": 0,
        "transformed_count": 0,
        "duplicates_removed": 0,
        "invalid_entries": 0,
        "warnings": [],
    }


def _merge_rules(payload_rules: Any, override_rules: Any) -> Dict[str, Any]:
    merged = dict(DEFAULT_RULES)
    if isinstance(payload_rules, dict):
        merged.update(payload_rules)
    if isinstance(override_rules, dict):
        merged.update(override_rules)
    return merged


def _ensure_iterable(messages: Any) -> Tuple[bool, Iterable[Any]]:
    if isinstance(messages, list):
        return True, messages
    if isinstance(messages, tuple):
        return True, list(messages)
    return False, []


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


def _apply_transformations(text: str, rules: PreparedRules) -> str:
    for pattern, target in rules.macros:
        text = pattern.sub(target, text)

    if rules.collapse_pattern is not None:
        text = rules.collapse_pattern.sub(" ", text).strip()

    if rules.strip_table is not None:
        text = text.translate(rules.strip_table)

    if rules.max_length is not None:
        text = text[: rules.max_length]

    if rules.lowercase:
        text = text.lower()

    return text


def enhance_messages(payload: Any, normalization_rules: Any | None = None) -> Dict[str, Any]:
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
    merged_rules = _merge_rules(payload_rules, normalization_rules)
    prepared_rules = PreparedRules.build(merged_rules)

    is_iterable, messages = _ensure_iterable(payload.get("messages"))
    if not is_iterable:
        stats["warnings"].append("Missing 'messages' iterable in payload.")
        response["error"] = "missing_messages"
        stats["processing_time_ms"] = (time.perf_counter() - timer_start) * 1000
        return response

    transformed: List[str] = []
    seen = set()
    duplicates_removed = 0

    for index, raw_entry in enumerate(messages):
        stats["original_count"] += 1

        ok, text = _stringify_entry(raw_entry, index, stats["warnings"])
        if not ok:
            stats["invalid_entries"] += 1
            continue

        text = _apply_transformations(text, prepared_rules)

        if prepared_rules.deduplicate:
            if text in seen:
                duplicates_removed += 1
                continue
            seen.add(text)

        transformed.append(text)

    stats["transformed_count"] = len(transformed)
    stats["duplicates_removed"] = duplicates_removed
    response["transformed"] = transformed

    stats["processing_time_ms"] = (time.perf_counter() - timer_start) * 1000
    return response


__all__ = ["enhance_messages", "DEFAULT_RULES", "PreparedRules"]
