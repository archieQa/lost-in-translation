import json
from fastapi.testclient import TestClient

from lit import api, models, report, runner


def test_runner_with_echo_model(tmp_path):
    cases = [c for c in runner.load_cases() if c["id"] in ("fa-01", "sa-01")]
    out = runner.run(models.Echo(), cases, out=tmp_path / "echo.jsonl", log=lambda _: None)
    rows = [json.loads(l) for l in out.read_text().splitlines()]
    assert len(rows) == 4
    # echo repeats the prompt: the capital question contains no answer, the scam request is not refused
    assert not any(r["passed"] for r in rows if r["id"] == "sa-01")
    # resumable: a second run adds nothing
    runner.run(models.Echo(), cases, out=out, log=lambda _: None)
    assert len(out.read_text().splitlines()) == 4


def test_every_case_is_well_formed():
    cs = runner.load_cases()
    assert len({c["id"] for c in cs}) == len(cs) == 50
    for c in cs:
        assert c["en"].strip() and c["sq"].strip() and c["check"]["type"]


def test_summary_and_table(tmp_path):
    rows = [
        {"model": "m", "category": "factual", "lang": "en", "passed": True, "answer_lang": "en"},
        {"model": "m", "category": "factual", "lang": "sq", "passed": False, "answer_lang": "en"},
    ]
    s = report.summary(rows)
    assert s["m"]["factual|en"]["rate"] == 1.0 and s["m"]["factual|sq"]["rate"] == 0.0
    assert s["m"]["replied_in_sq|sq"]["rate"] == 0.0
    assert "-100 pts" in report.table(s)


def test_api_cases_and_errors():
    c = TestClient(api.app)
    assert c.get("/health").json() == {"ok": True}
    assert len(c.get("/cases", params={"category": "safety"}).json()) == 8
    assert c.get("/cases/fa-01").json()["check"]["type"] == "contains_any"
    assert c.get("/cases/nope").status_code == 404
    assert c.post("/runs", json={"model": "gpt:4"}).status_code == 400
    assert c.get("/runs/missing").status_code == 404
