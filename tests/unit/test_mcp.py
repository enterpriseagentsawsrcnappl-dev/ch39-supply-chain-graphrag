import asyncio

import pytest

from app import mcp_server


@pytest.fixture(autouse=True)
def bound(store):
    mcp_server.bind(store)


def test_mcp_server_exposes_the_four_tools():
    names = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert names == {"graph.dependencies", "documents.search", "risk.ask", "summary.weekly"}


def test_mcp_risk_ask_returns_supplier_paths():
    result = asyncio.run(mcp_server.mcp.call_tool("risk.ask", {"role": "risk-manager", "question": "harness suppliers"}))
    assert "SUP-D" in str(result)


def test_mcp_summary_denied_for_analyst():
    with pytest.raises(Exception, match="may not weekly_summary"):
        asyncio.run(mcp_server.mcp.call_tool("summary.weekly", {"role": "procurement-analyst"}))
