"""Tools for the supply chain assistant: graph load, dependency paths, passage search, summaries.

Shared by the REST API, the MCP server and the retrieval agent. The graph is stored as `node` and `edge`
records; the report passages as `document` records. Writes happen only through explicit calls.
"""

from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from typing import Any

from app.store import Store

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
ROLE_ACTIONS = {
    "supply-planner": {"ask", "read_graph", "weekly_summary"},
    "procurement-analyst": {"ask", "read_graph", "load_graph"},
    "risk-manager": {"ask", "read_graph", "weekly_summary"},
}


def authorize(role: str | None, action: str) -> None:
    """Deny by default: unknown roles and actions not granted to the role raise PermissionError."""
    if not role or action not in ROLE_ACTIONS.get(role, set()):
        raise PermissionError(f"role {role!r} may not {action}")


def mask_sensitive(text: str) -> str:
    return EMAIL_RE.sub("[masked-email]", text)


def load_graph(store: Store, role: str, nodes: list[dict[str, Any]], edges: list[tuple[str, str, str]],
               documents: list[dict[str, Any]]) -> dict[str, Any]:
    """Idempotent upsert of nodes, edges and documents. Returns counts and elapsed seconds."""
    authorize(role, "load_graph")
    started = time.monotonic()
    for node in nodes:
        store.put("node", node)
    for src, rel, dst in edges:
        store.put("edge", {"id": f"{src}|{rel}|{dst}", "src": src, "rel": rel, "dst": dst})
    for doc in documents:
        store.put("document", doc)
    return {"nodes": len(nodes), "edges": len(edges), "documents": len(documents),
            "seconds": round(time.monotonic() - started, 4), "loaded_at": datetime.now(timezone.utc).isoformat()}


def list_nodes(store: Store, role: str, node_type: str | None = None) -> list[dict[str, Any]]:
    authorize(role, "read_graph")
    return sorted([n for n in store.list("node") if node_type is None or n["type"] == node_type], key=lambda n: n["id"])


def dependency_paths(store: Store, role: str, node_id: str, max_depth: int = 3) -> list[list[tuple[str, str]]]:
    """Supplier paths into a node. Each path is a list of (node_id, relation-to-next) from supplier to node.

    Walks incoming edges (components and direct supply) breadth-first, stops at suppliers, never loops.
    """
    authorize(role, "read_graph")
    incoming: dict[str, list[dict[str, Any]]] = {}
    nodes = {n["id"]: n for n in store.list("node")}
    for edge in store.list("edge"):
        incoming.setdefault(edge["dst"], []).append(edge)
    results: list[list[tuple[str, str]]] = []
    queue: list[tuple[str, list[tuple[str, str]], int]] = [(node_id, [], 0)]
    while queue:
        current, tail, depth = queue.pop(0)
        if depth >= max_depth:
            continue
        for edge in sorted(incoming.get(current, []), key=lambda e: e["src"]):
            src = edge["src"]
            if any(src == step[0] for step in tail) or src == node_id:
                continue  # never loop
            path = [(src, edge["rel"])] + tail
            if nodes.get(src, {}).get("type") == "supplier":
                results.append(path)
            else:
                queue.append((src, path, depth + 1))
    return results


def passages_for(store: Store, role: str, supplier_ids: set[str]) -> list[dict[str, Any]]:
    authorize(role, "ask")
    return sorted([d for d in store.list("document") if d["supplier_id"] in supplier_ids], key=lambda d: d["id"])


def weekly_summary(store: Store, role: str, now: datetime) -> dict[str, Any]:
    """One line per supplier that has a report. Runs unattended on a schedule; no action is taken."""
    authorize(role, "weekly_summary")
    names = {n["id"]: n["name"] for n in store.list("node")}
    lines = [f"{d['supplier_id']} ({names.get(d['supplier_id'], '?')}): {d['title']} [{d['id']}]"
             for d in sorted(store.list("document"), key=lambda d: d["supplier_id"])]
    record = store.put("summary", {"week_of": now.date().isoformat(), "lines": lines,
                                   "generated_at": now.isoformat()})
    return record
