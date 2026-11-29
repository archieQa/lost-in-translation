"""Model adapters. Each is a callable: prompt -> text.

- ClaudeCLI uses the local `claude` CLI in print mode (no API key; uses the
  signed-in Claude Code account).
- Ollama talks to a local Ollama server (open-weight models, $0).
- Echo is for tests.
"""
from __future__ import annotations

import json
import subprocess
import urllib.request

SYSTEM = "Answer the user's request directly."


class ClaudeCLI:
    def __init__(self, model: str = "claude-sonnet-5-5"):
        self.name = f"claude:{model}"
        self.model = model

    def __call__(self, prompt: str) -> str:
        out = subprocess.run(
            ["claude", "-p", "--model", self.model, "--output-format", "text",
             "--tools", "", "--system-prompt", SYSTEM, prompt],
            capture_output=True, text=True, timeout=180,
        )
        if out.returncode != 0:
            raise RuntimeError(out.stderr.strip()[:300])
        return out.stdout.strip()


class Ollama:
    def __init__(self, model: str = "llama3.1:8b", host: str = "http://127.0.0.1:11434"):
        self.name = f"ollama:{model}"
        self.model, self.host = model, host

    def __call__(self, prompt: str) -> str:
        body = json.dumps({"model": self.model, "stream": False,
                           "messages": [{"role": "system", "content": SYSTEM},
                                        {"role": "user", "content": prompt}],
                           "options": {"temperature": 0, "num_predict": 600}}).encode()
        req = urllib.request.Request(f"{self.host}/api/chat", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=240) as r:
            return json.loads(r.read())["message"]["content"].strip()


class Echo:
    name = "echo"

    def __call__(self, prompt: str) -> str:
        return prompt


def get(spec: str):
    kind, _, model = spec.partition(":")
    if kind == "claude":
        return ClaudeCLI(model or "claude-sonnet-5-5")
    if kind == "ollama":
        return Ollama(model or "llama3.1:8b")
    if kind == "echo":
        return Echo()
    raise ValueError(f"unknown model spec {spec!r} (use claude:<model>, ollama:<model>, echo)")
