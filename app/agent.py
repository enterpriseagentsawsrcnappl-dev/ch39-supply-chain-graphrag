"""Retrieval agent: graph first, then documents, then one combined answer.

Plain loop (no LangGraph; no approval gate): parse target -> graph dependency paths -> passages for the
suppliers on those paths -> combine. Each path is returned with its passage, or flagged as missing.
Flags: `no graph path` (nothing to answer from) and `no passage` (path without report support).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.llm import find_target
from app.store import Store
from app.tools import dependency_paths, list_nodes, mask_sensitive, passages_for


@dataclass
class RiskAnswer:
    answer: str
    suppliers: list[str]
    paths: list[dict[str, Any]] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    trace: list[str] = field(default_factory=list)


class RetrievalAgent:
    def __init__(self, store: Store, max_depth: int = 3) -> None:
        self._store = store
        self._max_depth = max_depth

    def answer(self, role: str, question: str) -> RiskAnswer:
        trace: list[str] = []
        target = find_target(question, list_nodes(self._store, role))
        if target is None:
            trace.append("target:none")
            return RiskAnswer("No part or assembly in the graph matches this question.", [], flags=["no graph path"], trace=trace)
        trace.append(f"target:{target['id']}")

        paths = dependency_paths(self._store, role, target["id"], self._max_depth)
        trace.append(f"graph_paths:{len(paths)}")
        if not paths:
            return RiskAnswer(f"No supplier path found into {target['id']}. Flagged for review.", [],
                              flags=["no graph path"], trace=trace)

        suppliers = sorted({path[0][0] for path in paths})
        docs = passages_for(self._store, role, set(suppliers))
        trace.append(f"passages:{len(docs)}")
        out_paths, flags = [], []
        for path in paths:
            supplier = path[0][0]
            support = [d for d in docs if d["supplier_id"] == supplier]
            if not support:
                flags.append(f"no passage for {supplier}")
            out_paths.append({"supplier_id": supplier, "route": _route(path, target["id"]),
                              "passages": [{"doc_id": d["id"], "text": mask_sensitive(d["passage"])} for d in support]})
        summary = ", ".join(suppliers)
        return RiskAnswer(f"Suppliers feeding {target['id']}: {summary}.", suppliers, out_paths, sorted(set(flags)), trace)


def _route(path: list[tuple[str, str]], target_id: str) -> str:
    """Render a path as SUP -rel-> PART -rel-> ASSEMBLY, ending at the target."""
    nodes = [step[0] for step in path] + [target_id]
    rels = [step[1] for step in path]
    out = nodes[0]
    for node, rel in zip(nodes[1:], rels):
        out += f" -{rel}-> {node}"
    return out
