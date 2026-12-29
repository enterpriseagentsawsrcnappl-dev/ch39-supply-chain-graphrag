import pytest
from fastapi.testclient import TestClient

from app import main
from app.seed import seed
from app.store import MemoryStore

PLANNER = {"X-Role": "supply-planner"}
ANALYST = {"X-Role": "procurement-analyst"}


@pytest.fixture
def client():
    store = MemoryStore()
    seed(store)
    main._state["store"] = store
    return TestClient(main.app)


def test_health(client):
    assert client.get("/health/live").json() == {"status": "ok"}


def test_missing_role_is_unauthenticated(client):
    r = client.post("/v1/questions", json={"question": "brake assembly suppliers"})
    assert r.status_code == 401 and r.json()["code"] == "unauthenticated"


def test_planner_cannot_load_graph(client):
    assert client.post("/v1/graph/load", headers=PLANNER).status_code == 403


def test_analyst_loads_graph(client):
    r = client.post("/v1/graph/load", headers=ANALYST)
    assert r.status_code == 201 and r.json()["nodes"] == 12


def test_question_returns_routes_and_passages(client):
    r = client.post("/v1/questions", json={"question": "Which suppliers feed the brake assembly?"}, headers=PLANNER)
    body = r.json()
    assert r.status_code == 200 and body["suppliers"] == ["SUP-A", "SUP-C"] and body["paths"][0]["passages"]


def test_question_validation(client):
    assert client.post("/v1/questions", json={"question": "a"}, headers=PLANNER).status_code == 422


def test_dependencies_and_not_found(client):
    assert client.get("/v1/nodes/PRT-BRK-100/dependencies", headers=PLANNER).json()["paths"]
    assert client.get("/v1/nodes/NOPE/dependencies", headers=PLANNER).status_code == 404


def test_weekly_summary_and_sample_questions(client):
    assert client.post("/v1/summaries/weekly", headers={"X-Role": "risk-manager"}).status_code == 201
    assert len(client.get("/v1/questions/sample", headers=PLANNER).json()) == 40


def test_openapi_documents_routes(client):
    spec = client.get("/openapi.json").json()
    for path in ("/v1/questions", "/v1/graph/load", "/v1/summaries/weekly"):
        assert "summary" in next(iter(spec["paths"][path].values()))
