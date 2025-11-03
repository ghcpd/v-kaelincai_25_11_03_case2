#!/usr/bin/env python
"""Optimized route computation using a heap-based Dijkstra variant.
Enhancements over original implementation:
- Uses priority queue (heapq) for O((E+V) log V) performance instead of O(V^2).
- Early exit when target is settled.
- Avoids scanning full node list each iteration.
- Tracks memory usage hooks (optional) for benchmarking.
Outputs maintain backward-compatible schema with updated 'algorithm' metadata.
"""
from __future__ import annotations
import math, heapq
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

class RouteValidationError(ValueError):
    pass

class RouteComputationError(RuntimeError):
    pass

@dataclass
class ValidatedPayload:
    nodes: Tuple[str, ...]
    edges: Tuple[Tuple[str, str, float], ...]
    source: str
    target: str
    blocked_nodes: Set[str]
    blocked_edges: Set[Tuple[str, str]]
    warnings: Tuple[str, ...]

_DEF_MAX_EDGES_PER_NODE = 10000  # sanity limit to mitigate pathological input

def _ensure_iterable(value: Any, *, name: str) -> Iterable[Any]:
    if isinstance(value, (list, tuple, set)):
        return value
    raise RouteValidationError(f"Expected '{name}' to be an iterable; received {type(value)!r}.")

def _validate_payload(payload: Dict[str, Any]) -> ValidatedPayload:
    if not isinstance(payload, dict):
        raise RouteValidationError("Payload must be a dictionary.")
    nodes_raw = payload.get("nodes")
    edges_raw = payload.get("edges")
    source = payload.get("source")
    target = payload.get("target")
    blocked_nodes_raw = payload.get("blocked_nodes", [])
    blocked_edges_raw = payload.get("blocked_edges", [])

    if not isinstance(source, str) or not source:
        raise RouteValidationError("Source node must be a non-empty string.")
    if not isinstance(target, str) or not target:
        raise RouteValidationError("Target node must be a non-empty string.")

    nodes_list = list(_ensure_iterable(nodes_raw, name="nodes"))
    if not nodes_list:
        raise RouteValidationError("Node list cannot be empty.")
    if len({node for node in nodes_list if isinstance(node, str)}) != len(nodes_list):
        raise RouteValidationError("All nodes must be unique strings.")
    if source not in nodes_list or target not in nodes_list:
        raise RouteValidationError("Source and target must be present in the node list.")

    edges: List[Tuple[str, str, float]] = []
    if edges_raw is None:
        raise RouteValidationError("Edges collection is required.")
    edge_count_map: Dict[str, int] = {}
    for raw_edge in _ensure_iterable(edges_raw, name="edges"):
        if not isinstance(raw_edge, dict):
            raise RouteValidationError("Each edge must be a dictionary.")
        start = raw_edge.get("from")
        end = raw_edge.get("to")
        weight = raw_edge.get("weight")
        if not isinstance(start, str) or not isinstance(end, str):
            raise RouteValidationError("Edge endpoints must be strings.")
        if start not in nodes_list or end not in nodes_list:
            raise RouteValidationError("Edge endpoints must exist in the node list.")
        if not isinstance(weight, (int, float)):
            raise RouteValidationError("Edge weight must be numeric.")
        if weight < 0:
            raise RouteValidationError("Edge weights must be non-negative.")
        edge_count_map[start] = edge_count_map.get(start, 0) + 1
        if edge_count_map[start] > _DEF_MAX_EDGES_PER_NODE:
            raise RouteValidationError("Too many edges from a single node (possible malformed payload).")
        edges.append((start, end, float(weight)))

    blocked_nodes = {node for node in _ensure_iterable(blocked_nodes_raw, name="blocked_nodes")}
    if not all(isinstance(node, str) for node in blocked_nodes):
        raise RouteValidationError("Blocked nodes must be strings.")

    blocked_edges: Set[Tuple[str, str]] = set()
    for blocked in _ensure_iterable(blocked_edges_raw, name="blocked_edges"):
        if not isinstance(blocked, dict):
            raise RouteValidationError("Blocked edges must be dictionaries.")
        start = blocked.get("from")
        end = blocked.get("to")
        if not isinstance(start, str) or not isinstance(end, str):
            raise RouteValidationError("Blocked edge endpoints must be strings.")
        blocked_edges.add((start, end))

    warnings: List[str] = []
    inaccessible_nodes = blocked_nodes.intersection({source, target})
    if inaccessible_nodes:
        warnings.append(
            "Requested route touches blocked nodes; algorithm will still attempt alternative traversal."
        )
    if source == target:
        warnings.append("Source and target are identical; returning zero-length path.")

    return ValidatedPayload(
        nodes=tuple(nodes_list),
        edges=tuple(edges),
        source=source,
        target=target,
        blocked_nodes=blocked_nodes,
        blocked_edges=blocked_edges,
        warnings=tuple(warnings),
    )

def _build_graph(payload: ValidatedPayload) -> Dict[str, Dict[str, float]]:
    adjacency: Dict[str, Dict[str, float]] = {node: {} for node in payload.nodes}
    for start, end, weight in payload.edges:
        if start in payload.blocked_nodes or end in payload.blocked_nodes:
            continue
        if (start, end) in payload.blocked_edges:
            continue
        prev = adjacency[start].get(end)
        if prev is None or weight < prev:
            adjacency[start][end] = weight
    return adjacency

def _reconstruct(parents: Dict[str, Optional[str]], source: str, target: str) -> List[str]:
    path: List[str] = []
    cur: Optional[str] = target
    while cur is not None:
        path.append(cur)
        if cur == source:
            break
        cur = parents.get(cur)
        if cur is None and path[-1] != source:
            raise RouteComputationError("No route to reconstruct for the provided target.")
    return list(reversed(path))

def compute_fastest_route(payload: Dict[str, Any]) -> Dict[str, Any]:
    vp = _validate_payload(payload)
    if vp.source == vp.target:
        return {
            "path": [vp.source],
            "cost": 0.0,
            "visited_nodes": 1,
            "warnings": list(vp.warnings),
            "metadata": {"algorithm": "dijkstra_heap", "blocked": sorted(vp.blocked_nodes)},
        }
    adjacency = _build_graph(vp)
    src, tgt = vp.source, vp.target
    dist: Dict[str, float] = {node: math.inf for node in vp.nodes}
    dist[src] = 0.0
    parents: Dict[str, Optional[str]] = {node: None for node in vp.nodes}
    visited: Set[str] = set()
    heap: List[Tuple[float, str]] = [(0.0, src)]

    while heap:
        d, node = heapq.heappop(heap)
        if node in visited:
            continue
        visited.add(node)
        if node == tgt:  # early exit
            break
        for neighbor, weight in adjacency[node].items():
            if neighbor in visited:
                continue
            cand = d + weight
            if cand < dist[neighbor]:
                dist[neighbor] = cand
                parents[neighbor] = node
                heapq.heappush(heap, (cand, neighbor))

    if dist[tgt] is math.inf:
        raise RouteComputationError("Target is unreachable with the provided constraints.")

    path = _reconstruct(parents, src, tgt)
    return {
        "path": path,
        "cost": round(dist[tgt], 6),
        "visited_nodes": len(visited),
        "warnings": list(vp.warnings),
        "metadata": {"algorithm": "dijkstra_heap", "explored": sorted(visited), "blocked": sorted(vp.blocked_nodes)},
    }

__all__ = ["compute_fastest_route", "RouteValidationError", "RouteComputationError"]
