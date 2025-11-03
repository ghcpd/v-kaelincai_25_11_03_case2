"""Baseline implementation of the record enhancement routine.

This module intentionally keeps a straightforward but inefficient approach to
processing datasets. It performs repeated scans when deduplicating and uses
string operations without caching. Despite the inefficiencies, the behaviour is
correct and is used as the reference point for optimization in Project B.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Tuple


Record = Dict[str, Any]
Result = Dict[str, Any]


def _coerce_record(index: int, record: Any) -> Tuple[Record | None, Dict[str, Any] | None]:
    """Validate a raw record and return a normalized mapping or an error."""

    if not isinstance(record, dict):
        return None, {"index": index, "error": "record is not a mapping"}

    required_fields = ["id", "name", "score", "tags"]
    for field in required_fields:
        if field not in record:
            return None, {"index": index, "error": f"missing field: {field}"}

    raw_id = record.get("id")
    raw_name = record.get("name")
    raw_score = record.get("score")
    raw_tags = record.get("tags")

    if raw_id is None:
        return None, {"index": index, "error": "id is null"}
    if raw_name is None:
        return None, {"index": index, "error": "name is null"}
    if not isinstance(raw_tags, Iterable) or isinstance(raw_tags, (str, bytes)):
        return None, {"index": index, "error": "tags must be iterable of strings"}

    try:
        score = float(raw_score)
    except (TypeError, ValueError):
        return None, {"index": index, "error": "score is not numeric"}

    # Inefficient normalization: repeated conversions instead of caching.
    norm_id = str(raw_id).strip()
    norm_name = str(raw_name).strip()
    norm_tags: List[str] = []
    for tag in raw_tags:
        if not isinstance(tag, (str, bytes)):
            return None, {"index": index, "error": "tag is not textual"}
        normalized_tag = str(tag).strip().lower()
        if normalized_tag:
            if normalized_tag not in norm_tags:  # O(n^2) containment checks
                norm_tags.append(normalized_tag)

    normalized: Record = {
        "id": norm_id,
        "name": norm_name,
        "score": score,
        "tags": norm_tags,
    }
    return normalized, None


def enhance_records(records: Any) -> Result:
    """Enhance raw records by normalizing fields and computing summary data.

    The baseline implementation keeps the algorithm intentionally naive. It
    repeatedly scans the growing sanitized list to deduplicate entries and
    accumulates statistics via explicit loops.
    """

    if not isinstance(records, list):
        return {
            "sanitized_records": [],
            "summary": {
                "total_records": 0,
                "unique_ids": 0,
                "mean_score": math.nan,
                "tag_frequencies": {},
                "duplicate_ids": [],
            },
            "errors": [
                {
                    "index": None,
                    "error": "input is not a list of records",
                }
            ],
        }

    sanitized: List[Record] = []
    errors: List[Dict[str, Any]] = []
    duplicate_ids: List[str] = []

    for index, record in enumerate(records):
        normalized, error = _coerce_record(index, record)
        if error:
            errors.append(error)
            continue

        # Deduplicate using repeated scans over the sanitized list.
        existing_index = None
        for idx, existing in enumerate(sanitized):
            if existing["id"] == normalized["id"]:
                existing_index = idx
                break

        if existing_index is not None:
            if sanitized[existing_index]["score"] < normalized["score"]:
                sanitized[existing_index] = normalized
            if normalized["id"] not in duplicate_ids:
                duplicate_ids.append(normalized["id"])
        else:
            sanitized.append(normalized)

    # Compute summary metrics with explicit loops (multiple passes).
    total_records = len(records)
    unique_ids = len(sanitized)
    mean_score = math.nan

    if sanitized:
        score_sum = 0.0
        for record in sanitized:
            score_sum += record["score"]
        mean_score = score_sum / len(sanitized)

    tag_frequencies: Dict[str, int] = {}
    for record in sanitized:
        for tag in record["tags"]:
            tag_frequencies[tag] = tag_frequencies.get(tag, 0) + 1

    summary = {
        "total_records": total_records,
        "unique_ids": unique_ids,
        "mean_score": mean_score,
        "tag_frequencies": tag_frequencies,
        "duplicate_ids": duplicate_ids,
    }

    return {
        "sanitized_records": sanitized,
        "summary": summary,
        "errors": errors,
    }


__all__ = ["enhance_records"]
