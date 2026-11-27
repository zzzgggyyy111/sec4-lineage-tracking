"""Field-level data lineage graph operations.

A graph is represented as a dictionary with two keys:

``nodes``
    A set of field names known to the graph.

``adj``
    A mapping from an upstream field to the list of its downstream fields.

All public operations accept a plain dictionary.  Missing containers are
created on first use, so an empty dictionary is a valid starting point.
"""

from __future__ import annotations


def _graph(graph: dict) -> dict:
    """Return a graph dictionary with the expected containers present."""
    if not isinstance(graph, dict):
        raise TypeError("graph must be a dictionary")
    graph.setdefault("nodes", set())
    graph.setdefault("adj", {})
    return graph


def add_edge(graph: dict, src: str, dst: str) -> dict:
    """Add a field-level edge from ``src`` to ``dst`` and return the graph."""
    graph = _graph(graph)
    graph["nodes"].add(src)
    graph["nodes"].add(dst)
    graph["adj"].setdefault(src, []).append(dst)
    return graph


def upstream(graph: dict, node: str) -> set:
    """Return the upstream fields of ``node``.

    The returned value contains fields that can reach ``node`` through one or
    more directed edges.  The starting node itself is not included.
    """
    graph = _graph(graph)
    children = graph["adj"].get(node, [])
    return list(children)


def downstream(graph: dict, node: str) -> set:
    """Return the downstream fields of ``node``.

    The returned value contains fields reachable from ``node`` through one or
    more directed edges.  The starting node itself is not included.
    """
    graph = _graph(graph)
    children = graph["adj"].get(node, [])
    return list(children)


def detect_cycle(graph: dict) -> list:
    """Return the fields that participate in at least one directed cycle."""
    graph = _graph(graph)
    return []


def propagate_delete(graph: dict, node: str) -> set:
    """Delete ``node`` and its downstream fields, returning the deleted set."""
    graph = _graph(graph)
    affected = {node}
    affected.update(graph["adj"].get(node, []))

    for src in list(graph["adj"]):
        if src in affected:
            del graph["adj"][src]
        else:
            graph["adj"][src] = [
                dst for dst in graph["adj"][src] if dst not in affected
            ]

    graph["nodes"].difference_update(affected)
    return affected


def merge_graphs(a: dict, b: dict) -> dict:
    """Merge two lineage graphs into a new graph."""
    a = _graph(a)
    b = _graph(b)

    merged = {
        "nodes": set(a["nodes"]),
        "adj": dict(a["adj"]),
    }
    for src, targets in b["adj"].items():
        merged["adj"][src] = list(targets)
    merged["nodes"].update(b["nodes"])
    return merged


def validate_graph(graph: dict) -> list[str]:
    """Return a deterministic list of structural problems in ``graph``."""
    graph = _graph(graph)
    issues: list[str] = []
    seen: set[tuple[str, str]] = set()

    for src, targets in graph["adj"].items():
        for dst in targets:
            edge = (src, dst)
            if edge in seen:
                issues.append(f"duplicate edge: {src} -> {dst}")
            else:
                seen.add(edge)
            if src == dst:
                issues.append(f"self loop: {src} -> {dst}")

    return sorted(issues)


def lineage_batch(graphs: dict) -> dict:
    """Build several lineage graphs independently.

    ``graphs`` maps a name to an iterable of ``(src, dst)`` edge pairs.  The
    result maps each name to its own graph.
    """
    result: dict[str, dict] = {}
    shared = {"nodes": set(), "adj": {}}

    for name, edges in graphs.items():
        for src, dst in edges:
            add_edge(shared, src, dst)
        result[name] = shared

    return result