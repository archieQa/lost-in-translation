"""FastAPI service: browse cases, start runs, read results.

    uv run uvicorn lit.api:app --reload      ->  http://127.0.0.1:8000/docs
"""
from __future__ import annotations

import threading
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from lit import models, report, runner

app = FastAPI(title="Lost in Translation", version="0.1.0",
              description="Albanian vs English LLM evaluation: cases, runs and results.")
JOBS: dict[str, dict] = {}


class RunRequest(BaseModel):
    model: str = "ollama:llama3.1:8b"
    category: str | None = None


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/cases")
def cases(category: str | None = None):
    cs = runner.load_cases()
    return [c for c in cs if category in (None, c["category"])]


@app.get("/cases/{case_id}")
def case(case_id: str):
    for c in runner.load_cases():
        if c["id"] == case_id:
            return c
    raise HTTPException(404, "no such case")


@app.post("/runs", status_code=202)
def start_run(req: RunRequest):
    try:
        model = models.get(req.model)
    except ValueError as e:
        raise HTTPException(400, str(e))
    cs = [c for c in runner.load_cases() if req.category in (None, c["category"])]
    job_id = uuid.uuid4().hex[:8]
    JOBS[job_id] = {"id": job_id, "model": model.name, "status": "running", "done": 0, "total": 2 * len(cs)}

    def work():
        def log(_):
            JOBS[job_id]["done"] += 1
        try:
            runner.run(model, cs, log=log)
            JOBS[job_id]["status"] = "finished"
        except Exception as e:  # surfaced to the caller
            JOBS[job_id].update(status="failed", error=str(e))

    threading.Thread(target=work, daemon=True).start()
    return JOBS[job_id]


@app.get("/runs/{job_id}")
def run_status(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404, "no such run")
    return JOBS[job_id]


@app.get("/results")
def results():
    return report.summary(report.load())


@app.get("/results/failures")
def failures(model: str | None = None, lang: str | None = None):
    rows = [r for r in report.load() if not r["passed"]]
    return [r for r in rows if model in (None, r["model"]) and lang in (None, r["lang"])]
