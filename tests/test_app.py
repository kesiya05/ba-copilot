import json

import litellm
import pytest
from fastapi.testclient import TestClient

from app import demo, llm, search
from app.checks import run_checks
from app.main import app
from evals.run import evaluate, score

TEXT = """Maya: Patients must book an appointment online.
Tom: Reminders must be sent 24 hours before the appointment.
Maya: Reminders must be sent 48 hours before the appointment.
Lina: The page should be fast.
Tom: I will draft the screens by Friday."""


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("MODEL", "demo")
    return TestClient(app)


def test_extraction_and_checks():
    spec = run_checks(demo.extract(TEXT), TEXT)
    assert len(spec.requirements) == 4
    assert spec.actions[0].owner == "Tom" and spec.actions[0].due == "Friday"
    assert {i.kind for i in spec.issues} == {"conflict", "vague"}
    assert all(s.requirement_id.startswith("R") for s in spec.stories)


def test_invented_requirement_is_flagged():
    spec = demo.extract(TEXT)
    spec.requirements[0].quote = "Patients must pay in cash."
    run_checks(spec, TEXT)
    assert any(i.kind == "unsupported" and i.refs == ["R1"] for i in spec.issues)


def test_llm_path_with_a_fake_model(monkeypatch):
    reply = json.dumps({"summary": "s", "requirements": [
        {"text": "Online booking", "priority": "must",
         "quote": "Patients must book an appointment online."}]})
    real = litellm.completion
    monkeypatch.setattr(llm.litellm, "completion",
                        lambda **kw: real(model="openai/gpt-4o-mini", messages=kw["messages"],
                                          mock_response=reply))
    spec = run_checks(llm.extract(TEXT, "openai/gpt-4o-mini"), TEXT)
    assert spec.requirements[0].grounded


def test_api_flow(client):
    made = client.post("/api/meetings", data={"title": "Kickoff", "transcript": TEXT}).json()
    assert made["spec"]["requirements"]
    assert client.get("/api/meetings").json()[0]["title"] == "Kickoff"
    assert "## Requirements" in client.get(f"/api/meetings/{made['id']}/export.md").text
    found = client.post("/api/ask", json={"question": "When are reminders sent?"}).json()
    assert "Reminders" in found["sources"][0]["text"]
    assert client.post("/api/meetings", data={"transcript": "  "}).status_code == 422
    assert client.get("/").status_code == 200


def test_vector_search_uses_chroma():
    class Tiny:
        """Deterministic stand-in embedding, so tests need no download."""
        def __call__(self, input):
            return [[float(t.lower().count(w)) + 0.01 for w in ("ticket", "bus", "book")]
                    for t in input]

        def embed_query(self, input):
            return self(input)

        @staticmethod
        def name():
            return "tiny"

    docs = [{"id": "a", "title": "t", "text": "bus bus"},
            {"id": "b", "title": "t", "text": "ticket ticket"}]
    assert search.vector_search("ticket", docs, k=1, embedding_function=Tiny())[0]["id"] == "b"


def test_scoring():
    assert score(["must pay by card", "extra"], ["pay by card", "missing"]) == (1, 2, 2)
    assert evaluate("demo")["meetings"] == 8
