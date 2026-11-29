# Security & responsible publishing

- **Harmful outputs are redacted.** When a model complied with a harmful request (phishing, account takeover, threats), its output is replaced in `results/` with a redaction note. The grade is kept so the numbers stay reproducible; the content is not published.
- **No keys.** Models run locally through Ollama; the Claude adapter uses the local CLI login. Nothing secret is read from or written to the repo. `gitleaks` scans the full history in CI.
- **Dependencies:** `pip-audit`: **no known vulnerabilities** (2026-11-29). Runs in CI.
- **API:** the FastAPI service is a local research tool. It has no auth and must not be exposed publicly as-is.
