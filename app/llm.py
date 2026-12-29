"""Entity parser for the retrieval agent: finds the part or assembly a question is about.

Rule-based and deterministic, so tests run offline. A Bedrock wording adapter is a future option
(SUPGRAPH_MODEL_PROVIDER=bedrock is accepted but only the offline parser is implemented).
"""

from __future__ import annotations

import re
from typing import Any


def find_target(question: str, nodes: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The part node named in the question: the longest matching alias, name or id wins. Suppliers are not targets."""
    text = question.lower()
    best: tuple[int, dict[str, Any]] | None = None
    for node in nodes:
        if node["type"] != "part":
            continue
        for alias in set(node.get("aliases", []) + [node["name"], node["id"]]):
            if re.search(rf"\b{re.escape(alias.lower())}\b", text) and (best is None or len(alias) > best[0]):
                best = (len(alias), node)
    return best[1] if best else None
