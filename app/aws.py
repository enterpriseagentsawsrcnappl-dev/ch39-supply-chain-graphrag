"""AWS adapters: Neptune Analytics for the graph and Bedrock Knowledge Bases for supplier reports.

Used only when SUPGRAPH_GRAPH_PROVIDER=neptune and SUPGRAPH_KB_ID is set. Not exercised by unit tests.
"""

from __future__ import annotations

from typing import Any

from app.config import Settings


class NeptuneGraphAdapter:
    """Reads dependency paths with openCypher on Neptune Analytics (read-only query)."""

    def __init__(self, settings: Settings) -> None:
        import boto3
        from botocore.config import Config

        cfg = Config(connect_timeout=5, read_timeout=10, retries={"max_attempts": 3, "mode": "standard"})
        self._client = boto3.client("neptune-graph", region_name=settings.aws_region, config=cfg)
        self._graph_id = settings.neptune_graph_id

    def paths_into(self, node_id: str, max_depth: int) -> list[dict[str, Any]]:
        query = (f"MATCH p = (s:supplier)-[*1..{int(max_depth)}]->(t {{id: $id}}) "
                 "RETURN [n IN nodes(p) | n.id] AS ids")
        resp = self._client.execute_open_cypher_query(graphIdentifier=self._graph_id, openCypherQuery=query,
                                                      parameters=f'{{"id": "{node_id}"}}')
        return resp.get("results", [])


class BedrockKnowledgeBaseAdapter:
    """Retrieves report passages from a Bedrock Knowledge Base (Retrieve API)."""

    def __init__(self, settings: Settings) -> None:
        import boto3

        self._client = boto3.client("bedrock-agent-runtime", region_name=settings.aws_region)
        self._kb_id = settings.kb_id

    def passages(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        resp = self._client.retrieve(knowledgeBaseId=self._kb_id,
                                     retrievalQuery={"text": query},
                                     retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": top_k}})
        return [{"text": r["content"]["text"], "location": r.get("location", {})} for r in resp.get("retrievalResults", [])]
