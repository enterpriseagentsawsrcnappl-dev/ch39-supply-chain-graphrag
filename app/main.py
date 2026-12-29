"""HTTP API for the supply chain GraphRAG assistant. Swagger UI at /docs, OpenAPI at /openapi.json.

The caller's role comes from the X-Role header set by the gateway, never from the body.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app import mcp_server
from app.agent import RetrievalAgent
from app.config import Settings, get_settings
from app.seed import DOCUMENTS, EDGES, NODES, QUESTIONS, seed
from app.store import Store, build_store
from app.tools import authorize, dependency_paths, list_nodes, load_graph, weekly_summary

app = FastAPI(
    title="Supply Chain GraphRAG Assistant (ch39)",
    version="0.1.0",
    description="Answers supply-risk questions from a supplier-part graph and attaches the supporting report "
                "passage to each path. Flags answers with no graph path or no passage. "
                "PRD: PRD-CH39-SUPPLY-CHAIN-GRAPHRAG.",
)


class ErrorOut(BaseModel):
    code: str
    message: str


class NodeOut(BaseModel):
    id: str
    type: str
    name: str
    aliases: list[str]


class PathStep(BaseModel):
    supplier_id: str
    route: str
    passages: list[dict[str, str]]


class QuestionIn(BaseModel):
    question: str = Field(min_length=3, max_length=400, examples=["Which suppliers feed the brake assembly?"])


class AnswerOut(BaseModel):
    answer: str
    suppliers: list[str]
    paths: list[PathStep]
    flags: list[str]
    trace: list[str]


class LoadOut(BaseModel):
    nodes: int
    edges: int
    documents: int
    seconds: float
    loaded_at: str


class SummaryOut(BaseModel):
    week_of: str
    lines: list[str]
    generated_at: str


_state: dict[str, Any] = {}


def get_store() -> Store:
    return _state["store"]


def get_role(request: Request) -> str:
    role = request.headers.get("X-Role")
    if not role:
        raise HTTPException(status_code=401, detail={"code": "unauthenticated", "message": "X-Role header is required"})
    return role


def require(action: str):
    def check(role: str = Depends(get_role)) -> str:
        try:
            authorize(role, action)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail={"code": "forbidden", "message": str(exc)}) from exc
        return role
    return check


@app.on_event("startup")
def startup() -> None:
    settings: Settings = get_settings()
    store = build_store(settings.database_url)
    seed(store)
    _state["store"] = store
    mcp_server.bind(store)


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, dict) else {"code": "error", "message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content=detail)


@app.get("/health/live", tags=["health"], summary="Liveness probe")
def live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"], summary="Readiness probe")
def ready() -> dict[str, Any]:
    s = get_settings()
    return {"status": "ok", "graph": s.graph_provider, "store": "postgres" if s.database_url else "memory"}


@app.get("/v1/nodes", response_model=list[NodeOut], tags=["graph"], summary="List suppliers, parts and plants",
         responses={401: {"model": ErrorOut}, 403: {"model": ErrorOut}})
def nodes(type: str | None = None, role: str = Depends(require("read_graph"))) -> list[NodeOut]:
    return [NodeOut(**n) for n in list_nodes(get_store(), role, type)]


@app.get("/v1/nodes/{node_id}/dependencies", tags=["graph"], summary="Supplier paths into a part or assembly",
         responses={401: {"model": ErrorOut}, 403: {"model": ErrorOut}, 404: {"model": ErrorOut}})
def dependencies(node_id: str, role: str = Depends(require("read_graph"))) -> dict[str, Any]:
    store = get_store()
    if store.get("node", node_id) is None:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "node not found"})
    paths = dependency_paths(store, role, node_id, get_settings().max_depth)
    return {"node_id": node_id, "paths": [[{"node": n, "rel": r} for n, r in p] for p in paths]}


@app.post("/v1/graph/load", response_model=LoadOut, status_code=201, tags=["graph"],
          summary="Load the synthetic supplier graph and reports (idempotent)",
          responses={401: {"model": ErrorOut}, 403: {"model": ErrorOut}})
def load(role: str = Depends(require("load_graph"))) -> LoadOut:
    result = load_graph(get_store(), role, NODES, EDGES, DOCUMENTS)
    return LoadOut(**result)


@app.post("/v1/questions", response_model=AnswerOut, tags=["questions"],
          summary="Ask a supply-risk question (graph path plus report passage)",
          responses={401: {"model": ErrorOut}, 403: {"model": ErrorOut}})
def ask(body: QuestionIn, role: str = Depends(require("ask"))) -> AnswerOut:
    result = RetrievalAgent(get_store(), get_settings().max_depth).answer(role, body.question)
    return AnswerOut(answer=result.answer, suppliers=result.suppliers, paths=[PathStep(**p) for p in result.paths],
                     flags=result.flags, trace=result.trace)


@app.get("/v1/questions/sample", tags=["questions"], summary="The 40 labelled test questions with reference suppliers",
         responses={401: {"model": ErrorOut}, 403: {"model": ErrorOut}})
def sample_questions(role: str = Depends(require("ask"))) -> list[dict[str, Any]]:
    return QUESTIONS


@app.post("/v1/summaries/weekly", response_model=SummaryOut, status_code=201, tags=["summaries"],
          summary="Produce the weekly supplier risk summary (runs unattended on a schedule)",
          responses={401: {"model": ErrorOut}, 403: {"model": ErrorOut}})
def summary(role: str = Depends(require("weekly_summary"))) -> SummaryOut:
    record = weekly_summary(get_store(), role, datetime.now(timezone.utc))
    return SummaryOut(**record)
