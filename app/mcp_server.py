"""MCP server exposing the graph and retrieval tools (Model Context Protocol, official Python SDK / FastMCP).

Run over stdio for an MCP client:  python -m app.mcp_server
Each tool takes `role`, which the host passes after its own check; `authorize` still applies.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from mcp.server.fastmcp import FastMCP

from app import tools as graph_tools
from app.agent import RetrievalAgent
from app.config import get_settings
from app.seed import seed
from app.store import Store, build_store

mcp = FastMCP("supply-chain-graphrag")
_store: Store | None = None


def bind(store: Store) -> None:
    global _store
    _store = store


def _s() -> Store:
    global _store
    if _store is None:
        store = build_store(get_settings().database_url)
        seed(store)
        bind(store)
    assert _store is not None
    return _store


@mcp.tool(name="graph.dependencies")
def graph_dependencies(role: str, node_id: str) -> list[list[list[str]]]:
    """Supplier paths into a part or assembly, as (node, relation) steps. Requires read_graph."""
    paths = graph_tools.dependency_paths(_s(), role, node_id, get_settings().max_depth)
    return [[[n, r] for n, r in p] for p in paths]


@mcp.tool(name="documents.search")
def documents_search(role: str, supplier_id: str) -> list[dict[str, Any]]:
    """Report passages for one supplier. Requires the ask permission."""
    return graph_tools.passages_for(_s(), role, {supplier_id})


@mcp.tool(name="risk.ask")
def risk_ask(role: str, question: str) -> dict[str, Any]:
    """Answer a supply-risk question with paths, passages and flags. Requires the ask permission."""
    result = RetrievalAgent(_s(), get_settings().max_depth).answer(role, question)
    return {"answer": result.answer, "suppliers": result.suppliers, "paths": result.paths, "flags": result.flags}


@mcp.tool(name="summary.weekly")
def summary_weekly(role: str) -> dict[str, Any]:
    """Weekly supplier risk summary. Requires the weekly_summary permission."""
    return graph_tools.weekly_summary(_s(), role, datetime.now(timezone.utc))


if __name__ == "__main__":
    mcp.run()
