# Supply Chain GraphRAG Assistant (ch39)

A retrieval assistant for automotive supply-risk questions. It walks a synthetic supplier-part-plant graph
to find which suppliers feed a part or assembly, attaches the supporting report passage to each path, and
flags any answer that has no graph path or no passage. A weekly summary runs without a user. All data is synthetic.

PRD: [PRD-CH39-SUPPLY-CHAIN-GRAPHRAG](../../../PRDs/PRD-CH39-SUPPLY-CHAIN-GRAPHRAG.md)

## Architecture

```
question ──> find_target (longest alias match on parts; plain rules)
          ──> dependency_paths (graph: incoming edges, breadth-first, depth <= SUPGRAPH_MAX_DEPTH, no loops)
          ──> passages_for (report documents for the suppliers on those paths)
          ──> answer: one route per path, passage or flag "no passage for <supplier>"
X-Role header ──> authorize(role, action)   deny by default
weekly_summary ──> one line per reported supplier (no action taken; scheduled in AWS)
Store: MemoryStore (tests) / PostgresStore (compose); nodes, edges, documents, summaries
```

Edge meaning: `supplier -supplies-> part`, `part -component_of-> assembly`, `assembly -built_at-> plant`.

The agent is a plain loop (no LangGraph): there is no approval gate in this PRD.

## Endpoints

Swagger UI: http://localhost:19039/docs (OpenAPI at `/openapi.json`). All routes except health need `X-Role`.

| Method | Path | Role | Purpose |
|---|---|---|---|
| GET | `/health/live`, `/health/ready` | none | probes |
| GET | `/v1/nodes?type=` | read_graph | suppliers, parts and plants |
| GET | `/v1/nodes/{node_id}/dependencies` | read_graph | supplier paths into a node (404 if unknown) |
| POST | `/v1/graph/load` | procurement-analyst | load the synthetic graph and reports (201, idempotent) |
| POST | `/v1/questions` | ask | answer with routes, passages and flags |
| GET | `/v1/questions/sample` | ask | the 40 labelled test questions |
| POST | `/v1/summaries/weekly` | risk-manager, supply-planner | weekly summary (201) |

Roles: `supply-planner` (ask, read, weekly summary), `procurement-analyst` (ask, read, load graph),
`risk-manager` (ask, read, weekly summary). Errors use `{"code", "message"}`.

## MCP tools

`python -m app.mcp_server` (stdio). Each tool takes `role`.

| Tool | Purpose |
|---|---|
| `graph.dependencies` | supplier paths into a part or assembly |
| `documents.search` | report passages for one supplier |
| `risk.ask` | question answer with paths, passages and flags |
| `summary.weekly` | weekly supplier summary |

## Run with Docker Compose

```
docker compose up --build
curl -X POST -H 'X-Role: procurement-analyst' http://localhost:19039/v1/graph/load
curl -X POST -H 'X-Role: supply-planner' -H 'Content-Type: application/json' \
  -d '{"question":"Which suppliers feed the brake assembly?"}' http://localhost:19039/v1/questions
```

Postgres (pgvector image; the PRD's retrieval runs on the graph and documents here, so no vector column is used) listens on port 25039.
The demo database password in `docker-compose.yml` is local only.

## Tests

```
python -m pytest -q tests/unit --cov=app --cov-report=term
```

Measured: **27 passed**. Line coverage of `app/`: **86%** overall; **91%** excluding `app/aws.py`
(AWS adapters, excluded by convention; no unit tests).

PRD acceptance criteria covered by tests:
- on 40 test questions the dependency path matches the reference for at least 85%
  (`test_forty_test_questions_match_reference_paths_at_least_85_percent`; the reference was written by hand, and the rule-based walk matches all 40)
- each answer shows a path and a passage, or says which is missing (`test_each_answer_shows_path_and_passage`, `test_missing_passage_is_flagged`)
- graph load completes in under 20 minutes (`test_graph_load_is_idempotent_and_fast`, offline timing only)
- weekly summary runs unattended (`test_weekly_summary_lists_every_reported_supplier`; no HTTP or user step is needed)
- flag answers that lack a graph path (`test_question_without_graph_path_is_flagged`)
- safety: deny by default per role; the walk terminates on a cycle; e-mail addresses are masked

## Docker verification (measured)

- `GET /health/live` returned `{"status":"ok"}`.
- `POST /v1/graph/load` (procurement-analyst) returned 201: 12 nodes, 11 edges, 4 documents.
- `POST /v1/questions` ("Which suppliers feed the brake assembly?") returned suppliers `SUP-A` and `SUP-C`, each with a route and a report passage.
- `GET /v1/nodes/PRT-DRV-500/dependencies` returned three supplier paths (SUP-A, SUP-B via the ECU, SUP-D via the harness).

## Not exercised

- `app/aws.py`: Amazon Neptune Analytics (openCypher) and Bedrock Knowledge Bases (Retrieve) are written but no test calls them. The offline graph is the store-backed walk, not Neptune.
- Amazon S3 and AWS Glue (graph load), AWS Lambda (read tools) and Amazon Bedrock (answers) are not called in code.
- The weekly schedule itself (EventBridge) is not configured; the summary function is only called directly.
- The 40-question check uses hand-written reference paths on synthetic data, not a labelled production set.
- The "graph load under 20 minutes" target is measured only for the synthetic load (milliseconds).
