import pytest

from app.tools import authorize, dependency_paths, load_graph, mask_sensitive, passages_for, weekly_summary
from app.seed import DOCUMENTS, EDGES, NODES
from datetime import datetime, timezone

NOW = datetime(2026, 12, 29, tzinfo=timezone.utc)


def _suppliers(paths):
    return sorted({p[0][0] for p in paths})


def test_brake_assembly_dependencies_reach_both_suppliers(store):
    paths = dependency_paths(store, "supply-planner", "PRT-BRK-100")
    assert _suppliers(paths) == ["SUP-A", "SUP-C"]


def test_dependency_route_is_supplier_to_target(store):
    paths = dependency_paths(store, "supply-planner", "PRT-BRK-100")
    route = [p for p in paths if p[0][0] == "SUP-A"][0]
    assert route == [("SUP-A", "supplies"), ("PRT-CST-200", "component_of")]


def test_graph_walk_terminates_on_a_cycle(store):
    store.put("edge", {"id": "cycle", "src": "PRT-BRK-100", "rel": "component_of", "dst": "PRT-CST-200"})
    paths = dependency_paths(store, "supply-planner", "PRT-BRK-100")
    assert _suppliers(paths) == ["SUP-A", "SUP-C"]


def test_passages_come_only_from_requested_suppliers(store):
    docs = passages_for(store, "supply-planner", {"SUP-A"})
    assert [d["id"] for d in docs] == ["REP-2026-01"]


def test_mask_hides_email_addresses():
    assert mask_sensitive("contact buyer@example.test today") == "contact [masked-email] today"


def test_weekly_summary_lists_every_reported_supplier(store):
    record = weekly_summary(store, "risk-manager", NOW)
    assert len(record["lines"]) == len(DOCUMENTS)


def test_deny_by_default_for_roles():
    with pytest.raises(PermissionError):
        authorize(None, "ask")
    with pytest.raises(PermissionError):
        authorize("supply-planner", "load_graph")
    with pytest.raises(PermissionError):
        authorize("procurement-analyst", "weekly_summary")


def test_graph_load_is_idempotent_and_fast(store):
    result = load_graph(store, "procurement-analyst", NODES, EDGES, DOCUMENTS)
    assert result["seconds"] < 20 * 60 and len(store.list("node")) == len(NODES)
    load_graph(store, "procurement-analyst", NODES, EDGES, DOCUMENTS)
    assert len(store.list("edge")) == len(EDGES)
