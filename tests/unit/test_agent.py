from app.agent import RetrievalAgent
from app.llm import find_target
from app.seed import QUESTIONS
from app.tools import list_nodes


def test_forty_test_questions_match_reference_paths_at_least_85_percent(store):
    agent = RetrievalAgent(store)
    assert len(QUESTIONS) == 40
    matched = sum(agent.answer("supply-planner", q["question"]).suppliers == q["expected_suppliers"] for q in QUESTIONS)
    assert matched / len(QUESTIONS) >= 0.85


def test_each_answer_shows_path_and_passage(store):
    result = RetrievalAgent(store).answer("supply-planner", "Which suppliers feed the brake assembly?")
    assert result.flags == []
    for path in result.paths:
        assert path["route"].endswith("PRT-BRK-100") and path["passages"]


def test_missing_passage_is_flagged(store):
    for d in store.list("document"):
        if d["supplier_id"] == "SUP-A":
            store.put("document", {**d, "supplier_id": "SUP-Z"})  # SUP-A loses its report
    result = RetrievalAgent(store).answer("supply-planner", "Who supplies the caliper casting?")
    assert "no passage for SUP-A" in result.flags


def test_question_without_graph_path_is_flagged(store):
    store.put("node", {"id": "PRT-ORPHAN", "type": "part", "name": "Orphan bracket", "aliases": ["orphan"]})
    result = RetrievalAgent(store).answer("supply-planner", "Who supplies the orphan bracket?")
    assert result.flags == ["no graph path"] and result.suppliers == []


def test_unknown_part_is_flagged_not_guessed(store):
    result = RetrievalAgent(store).answer("supply-planner", "Who supplies the sunroof?")
    assert "no graph path" in result.flags and result.suppliers == []


def test_longest_alias_wins_for_a_part(store):
    target = find_target("who supplies the brake controller ECU", list_nodes(store, "supply-planner"))
    assert target["id"] == "PRT-ECU-300"


def test_trace_records_each_step(store):
    trace = RetrievalAgent(store).answer("risk-manager", "Who supplies the wiring harness?").trace
    assert trace[0] == "target:PRT-HRN-400" and any(t.startswith("graph_paths") for t in trace)
