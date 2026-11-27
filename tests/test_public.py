"""Public contract tests for field-level lineage tracking."""

from lineaget import (
    add_edge,
    detect_cycle,
    downstream,
    lineage_batch,
    propagate_delete,
    validate_graph,
)


def test_add_edge_is_visible_without_duplicate_rows():
    graph = {}
    add_edge(graph, "orders.id", "sales.amount")
    add_edge(graph, "orders.id", "sales.amount")

    assert validate_graph(graph) == []


def test_downstream_follows_multiple_hops():
    graph = {}
    add_edge(graph, "raw.events.id", "clean.events.id")
    add_edge(graph, "clean.events.id", "analytics.fact.id")
    add_edge(graph, "analytics.fact.id", "report.daily.id")
    add_edge(graph, "clean.events.id", "audit.changes.id")

    assert downstream(graph, "raw.events.id") == {
        "clean.events.id",
        "analytics.fact.id",
        "report.daily.id",
        "audit.changes.id",
    }


def test_delete_propagates_to_every_downstream_field():
    graph = {}
    add_edge(graph, "raw.events.id", "clean.events.id")
    add_edge(graph, "clean.events.id", "report.daily.id")
    add_edge(graph, "clean.events.id", "audit.changes.id")
    add_edge(graph, "audit.changes.id", "archive.changes.id")

    removed = propagate_delete(graph, "raw.events.id")

    assert removed == {
        "raw.events.id",
        "clean.events.id",
        "report.daily.id",
        "audit.changes.id",
        "archive.changes.id",
    }
    assert graph["nodes"] == set()
    assert graph["adj"] == {}


def test_detect_cycle_finds_a_directed_cycle():
    graph = {}
    add_edge(graph, "a", "b")
    add_edge(graph, "b", "c")
    add_edge(graph, "c", "a")
    add_edge(graph, "c", "d")

    cycles = detect_cycle(graph)

    assert cycles
    assert set(cycles) == {"a", "b", "c"}


def test_batch_builds_independent_graphs():
    batch = lineage_batch(
        {
            "sales": [
                ("orders.id", "sales.amount"),
                ("sales.amount", "report.revenue"),
            ],
            "risk": [("users.id", "risk.flag")],
        }
    )

    assert batch["sales"] is not batch["risk"]
    assert downstream(batch["sales"], "users.id") == set()
    assert downstream(batch["risk"], "orders.id") == set()
    assert downstream(batch["sales"], "orders.id") == {
        "sales.amount",
        "report.revenue",
    }
    assert downstream(batch["risk"], "users.id") == {"risk.flag"}