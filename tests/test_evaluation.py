from evaluation.core import evaluate, score
from evaluation.api import create_app
from fastapi.testclient import TestClient

CASES = [{"id": "one", "prompt": "What is 2+2?", "expected": "4"}]


def fake(endpoint, model, prompt, key):
    return {"answer": "4", "usage": {"prompt_tokens": 10, "completion_tokens": 2}}


def test_cost_and_score():
    row = evaluate(
        CASES,
        ["test"],
        "unused",
        fake,
        {"test": {"input_per_million": 1, "output_per_million": 2}},
    )[0]
    assert row["estimated_cost_usd"] == 14 / 1e6 and row["exact_match"]


def test_missing_usage_unknown():
    row = evaluate(CASES, ["test"], "unused", lambda *args: {"answer": "4"})[0]
    assert row["input_tokens"] is None and row["estimated_cost_usd"] is None


def test_error_is_not_quality_failure():
    def bad(*args):
        raise TimeoutError()

    row = evaluate(CASES, ["test"], "unused", bad)[0]
    assert row["status"] == "error" and row["exact_match"] is None


def test_roundtrip(tmp_path):
    c = TestClient(create_app(tmp_path / "runs.db", runner=lambda *a, **k: []))
    r = c.post("/runs", json={"cases": CASES, "models": ["local"]})
    assert r.status_code == 201
    assert c.get("/runs/" + r.json()["id"]).json() == r.json()
    assert len(c.get("/runs").json()) == 1
    assert (
        c.post("/runs", json={"cases": CASES * 2, "models": ["local"]}).status_code
        == 422
    )
    assert (
        c.post("/runs", json={"cases": CASES, "models": ["unconfigured"]}).status_code
        == 422
    )


def test_model_comparison_preserves_identity_and_errors():
    def provider(endpoint, model, prompt, key):
        if model == "unavailable":
            raise TimeoutError()
        return {"answer": "4" if model == "correct" else "5"}
    rows = evaluate(CASES, ["correct", "incorrect", "unavailable"], "unused", provider)
    assert [r["model"] for r in rows] == ["correct", "incorrect", "unavailable"]
    assert [r["exact_match"] for r in rows] == [True, False, None]
    assert all(r["latency_ms"] >= 0 for r in rows)
