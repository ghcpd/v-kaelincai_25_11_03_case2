"""Optimized enhancement routine with linear-time aggregation and caching."""

from __future__ import annotations

import math
import time
from collections import Counter
from functools import lru_cache
from statistics import fmean
from typing import Any, Dict, Iterable, List, Tuple

Record = Dict[str, Any]
Result = Dict[str, Any]


@lru_cache(maxsize=2048)
def _normalize_tag(tag: str) -> str:
    return tag.strip().lower()


def _normalize_scalar(value: Any) -> str:
    return str(value).strip()


def _coerce_record(index: int, record: Any) -> Tuple[Record | None, Dict[str, Any] | None]:
    if not isinstance(record, dict):
        return None, {"index": index, "error": "record is not a mapping"}

    try:
        raw_id = record["id"]
        raw_name = record["name"]
        raw_score = record["score"]
        tags = record["tags"]
    except KeyError as exc:  # missing key
        return None, {"index": index, "error": f"missing field: {exc.args[0]}"}
    except TypeError:
        return None, {"index": index, "error": "score is not numeric"}

    if raw_id is None:
        return None, {"index": index, "error": "id is null"}
    if raw_name is None:
        return None, {"index": index, "error": "name is null"}

    try:
        score = float(raw_score)
    except (TypeError, ValueError):
        return None, {"index": index, "error": "score is not numeric"}

    record_id = _normalize_scalar(raw_id)
    name = _normalize_scalar(raw_name)

    if not record_id:
        return None, {"index": index, "error": "id is empty"}
    if not name:
        return None, {"index": index, "error": "name is empty"}

    if not isinstance(tags, Iterable) or isinstance(tags, (str, bytes)):
        return None, {"index": index, "error": "tags must be iterable of strings"}

    normalized_tags: List[str] = []
    seen_tags = set()
    for raw_tag in tags:
        if not isinstance(raw_tag, (str, bytes)):
            return None, {"index": index, "error": "tag is not textual"}
        normalized_tag = _normalize_tag(str(raw_tag))
        if normalized_tag and normalized_tag not in seen_tags:
            seen_tags.add(normalized_tag)
            normalized_tags.append(normalized_tag)

    return {
        "id": record_id,
        "name": name,
        "score": score,
        "tags": normalized_tags,
    }, None


def enhance_records(records: Any) -> Result:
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
            "runtime_seconds": 0.0,
        }

    start = time.perf_counter()

    best_by_id: Dict[str, Record] = {}
    errors: List[Dict[str, Any]] = []
    duplicate_ids: set[str] = set()

    for index, record in enumerate(records):
        normalized, error = _coerce_record(index, record)
        if error:
            errors.append(error)
            continue

        existing = best_by_id.get(normalized["id"])
        if existing is None or existing["score"] < normalized["score"]:
            best_by_id[normalized["id"]] = normalized
        if existing is not None:
            duplicate_ids.add(normalized["id"])

    sanitized_order = sorted(best_by_id.values(), key=lambda rec: rec["id"])

    tag_counter: Counter[str] = Counter()
    for record in sanitized_order:
        tag_counter.update(record["tags"])

    mean_score = math.nan
    if sanitized_order:
        mean_score = fmean(record["score"] for record in sanitized_order)

    summary = {
        "total_records": len(records),
        "unique_ids": len(sanitized_order),
        "mean_score": mean_score,
        "tag_frequencies": dict(sorted(tag_counter.items())),
        "duplicate_ids": sorted(duplicate_ids),
    }

    runtime = time.perf_counter() - start

    return {
        "sanitized_records": sanitized_order,
        "summary": summary,
        "errors": errors,
        "runtime_seconds": runtime,
    }


__all__ = ["enhance_records"]
