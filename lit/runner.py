"""Run every case in both languages against a model, grade it, save JSONL.

    uv run python -m lit.runner ollama:llama3.1:8b claude:claude-sonnet-5-5

Results land in results/<model>.jsonl, one line per (case, language). A run is
resumable: rows already in the file are skipped, so a crash costs nothing.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import yaml

from lit import graders, models

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "cases" / "cases.yaml"
RESULTS = ROOT / "results"


def load_cases(path: Path = CASES) -> list[dict]:
    return yaml.safe_load(path.read_text())


def result_path(model_name: str) -> Path:
    return RESULTS / (model_name.replace(":", "__").replace("/", "_") + ".jsonl")


def run(model, cases: list[dict] | None = None, out: Path | None = None, log=print) -> Path:
    cases = cases or load_cases()
    out = out or result_path(model.name)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            if not r.get("error"):  # failed calls (timeouts) are retried on the next run
                done.add((r["id"], r["lang"]))
    with out.open("a") as f:
        for c in cases:
            for lang in ("en", "sq"):
                if (c["id"], lang) in done:
                    continue
                t0 = time.time()
                try:
                    text, err = model(c[lang]), None
                except Exception as e:  # keep going; record the failure
                    text, err = "", str(e)
                ok, note = graders.grade(c["check"], text, lang) if not err else (False, "error")
                row = {"id": c["id"], "category": c["category"], "lang": lang, "model": model.name,
                       "passed": ok, "note": note, "answer_lang": graders.detect_lang(text),
                       "seconds": round(time.time() - t0, 2), "error": err,
                       "prompt": c[lang], "response": text}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                log(f"{model.name:28} {c['id']:6} {lang}  {'PASS' if ok else 'fail'}  {note}")
    return out


if __name__ == "__main__":
    for spec in sys.argv[1:] or ["ollama:llama3.1:8b"]:
        run(models.get(spec))
