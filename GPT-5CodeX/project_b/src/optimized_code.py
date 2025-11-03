from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, MutableMapping, Optional, Sequence, Set, Tuple


class RouteValidationError(ValueError):
    """Raised when incoming payloads fail structural validation."""


class RouteComputationError(RuntimeError):
    """Raised when the requested route cannot be produced for a valid payload."""


@dataclass(frozen=True)
class ValidatedPayload:
    nodes: Tuple[str, ...]
    edges: Tuple[Tuple[str, str, float], ...]
    source: str
    target: str
    blocked_nodes: frozenset[str]
    blocked_edges: frozenset[Tuple[str, str]]
    warnings: Tuple[str, ...]


def _ensure_iterable(value: Any, *, name: str) -> Iterable[Any]:
    if isinstance(value, (list, tuple, set)):
        return value
    if value is None:
        raise RouteValidationError(f"Expected '{name}' to be provided; received None.")
    if isinstance(value, dict):
        return value.values()
    raise RouteValidationError(
        f"Expected '{name}' to be an iterable collection; received {type(value)!r}."
    )


def _validate_payload(payload: Dict[str, Any]) -> ValidatedPayload:
    if not isinstance(payload, dict):
        raise RouteValidationError("Payload must be supplied as a dictionary.")

    nodes_raw = payload.get("nodes")
    edges_raw = payload.get("edges")
    source = payload.get("source")
    target = payload.get("target")
    blocked_nodes_raw = payload.get("blocked_nodes", [])
    blocked_edges_raw = payload.get("blocked_edges", [])

    if not isinstance(source, str) or not source.strip():
        raise RouteValidationError("Source node must be a non-empty string.")
    if not isinstance(target, str) or not target.strip():
        raise RouteValidationError("Target node must be a non-empty string.")

    nodes: List[str] = []
    seen_nodes: Set[str] = set()
    for node in _ensure_iterable(nodes_raw, name="nodes"):
        if not isinstance(node, str) or not node:
            raise RouteValidationError("Each node identifier must be a non-empty string.")
        if node in seen_nodes:
            raise RouteValidationError(f"Duplicate node identifier detected: {node!r}.")
        seen_nodes.add(node)
        nodes.append(node)

    if not nodes:
        raise RouteValidationError("At least one node must be supplied.")
    if source not in seen_nodes or target not in seen_nodes:
        raise RouteValidationError("Source and target nodes must be present in the node set.")

    edges: List[Tuple[str, str, float]] = []
    for raw_edge in _ensure_iterable(edges_raw, name="edges"):
        if not isinstance(raw_edge, dict):
            raise RouteValidationError("Edges must be dictionaries with 'from', 'to', and 'weight'.")
        start = raw_edge.get("from")
        end = raw_edge.get("to")
        weight = raw_edge.get("weight")
        if not isinstance(start, str) or not isinstance(end, str):
            raise RouteValidationError("Edge endpoints must be strings.")
        if start not in seen_nodes or end not in seen_nodes:
            raise RouteValidationError("Edge endpoints must exist within the declared nodes.")
        if not isinstance(weight, (int, float)):
            raise RouteValidationError("Edge weight must be numeric.")
        if weight < 0:
            raise RouteValidationError("Edge weight cannot be negative.")
        edges.append((start, end, float(weight)))

    blocked_nodes: Set[str] = set()
    for node in _ensure_iterable(blocked_nodes_raw, name="blocked_nodes"):
        if not isinstance(node, str) or not node:
            raise RouteValidationError("Blocked node identifiers must be non-empty strings.")
        if node not in seen_nodes:
            raise RouteValidationError(f"Blocked node {node!r} is not part of the graph definition.")
        blocked_nodes.add(node)

    blocked_edges: Set[Tuple[str, str]] = set()
    for raw_blocked in _ensure_iterable(blocked_edges_raw, name="blocked_edges"):
        if not isinstance(raw_blocked, dict):
            raise RouteValidationError("Blocked edges must be dictionaries with 'from' and 'to'.")
        start = raw_blocked.get("from")
        end = raw_blocked.get("to")
        if not isinstance(start, str) or not isinstance(end, str):
            raise RouteValidationError("Blocked edge endpoints must be strings.")
        if start not in seen_nodes or end not in seen_nodes:
            raise RouteValidationError("Blocked edge endpoints must exist in the node set.")
        blocked_edges.add((start, end))

    warnings: List[str] = []
    if source == target:
        warnings.append("Source and target are identical; returning zero-length path.")
    if blocked_nodes.intersection({source, target}):
        warnings.append(
            "Requested route touches blocked nodes; algorithm will still attempt alternative traversal."
        )

    return ValidatedPayload(
        nodes=tuple(nodes),
        edges=tuple(edges),
        source=source,
        target=target,
        blocked_nodes=frozenset(blocked_nodes),
        blocked_edges=frozenset(blocked_edges),
        warnings=tuple(warnings),
    )


def _build_adjacency(payload: ValidatedPayload) -> Dict[str, Dict[str, float]]:
    adjacency: Dict[str, Dict[str, float]] = {node: {} for node in payload.nodes}
    for start, end, weight in payload.edges:
        if start in payload.blocked_nodes or end in payload.blocked_nodes:
            continue
        if (start, end) in payload.blocked_edges:
            continue
        current_weight = adjacency[start].get(end)
        if current_weight is None or weight < current_weight:
            adjacency[start][end] = weight
    return adjacency


def _reconstruct_path(parents: MutableMapping[str, Optional[str]], source: str, target: str) -> List[str]:
    if target not in parents and target != source:
        raise RouteComputationError("Target node has no recorded predecessor; path reconstruction failed.")

    path: List[str] = []
    current: Optional[str] = target
    while current is not None:
        path.append(current)
        if current == source:
            break
        current = parents.get(current)
    if not path or path[-1] != source:
        raise RouteComputationError("Unable to reconstruct a valid route to the source node.")
    path.reverse()
    return path


def compute_fastest_route(payload: Dict[str, Any]) -> Dict[str, Any]:
    validated = _validate_payload(payload)

    if validated.source == validated.target:
        return {
            "path": [validated.source],
            "cost": 0.0,
            "visited_nodes": 1,
            "warnings": list(validated.warnings),
            "metadata": {
                "algorithm": "dijkstra_heap",
                "blocked": sorted(validated.blocked_nodes),
            },
        }

    adjacency = _build_adjacency(validated)
    distances: Dict[str, float] = {node: math.inf for node in validated.nodes}
    parents: Dict[str, Optional[str]] = {}
    visited: Set[str] = set()
    queue: List[Tuple[float, str]] = []

    distances[validated.source] = 0.0
    heapq.heappush(queue, (0.0, validated.source))

    while queue:
        current_distance, node = heapq.heappop(queue)
        if node in visited:
            continue
        visited.add(node)
        if node == validated.target:
            break

        for neighbor, weight in adjacency[node].items():
            if neighbor in visited:
                continue
            candidate = current_distance + weight
            if candidate + 1e-12 < distances[neighbor]:
                distances[neighbor] = candidate
                parents[neighbor] = node
                heapq.heappush(queue, (candidate, neighbor))

    if distances[validated.target] is math.inf:
        raise RouteComputationError("Target is unreachable with the provided constraints.")

    path = _reconstruct_path(parents, validated.source, validated.target)

    return {
        "path": path,
        "cost": round(distances[validated.target], 6),
        "visited_nodes": len(visited),
        "warnings": list(validated.warnings),
        "metadata": {
            "algorithm": "dijkstra_heap",
            "explored": sorted(visited),
            "blocked": sorted(validated.blocked_nodes),
        },
    }


__all__ = [
    "compute_fastest_route",
    "RouteValidationError",
    "RouteComputationError",
]
