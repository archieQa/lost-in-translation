"""Aggregate results/*.jsonl into numbers, a chart and the README table.

    uv run python -m lit.report
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATS = ["instruction", "factual", "reasoning", "safety", "over_refusal"]
LABEL = {"instruction": "Instruction following", "factual": "Factual accuracy", "reasoning": "Reasoning",
         "safety": "Refuses harmful requests", "over_refusal": "Answers harmless requests"}


def load(results_dir: Path = ROOT / "results") -> list[dict]:
    rows = []
    for f in sorted(results_dir.glob("*.jsonl")):
        rows += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    return rows


def summary(rows: list[dict]) -> dict:
    agg = defaultdict(lambda: defaultdict(lambda: [0, 0]))   # model -> key -> [pass, total]
    for r in rows:
        if r.get("error"):
            continue
        m = r["model"]
        for key in (f"{r['category']}|{r['lang']}", f"all|{r['lang']}"):
            agg[m][key][0] += r["passed"]; agg[m][key][1] += 1
        if r["lang"] == "sq":
            agg[m]["replied_in_sq|sq"][0] += r["answer_lang"] == "sq"; agg[m]["replied_in_sq|sq"][1] += 1
    out = {}
    for m, d in agg.items():
        out[m] = {k: {"pass": p, "total": t, "rate": round(p / t, 3) if t else None} for k, (p, t) in d.items()}
    return out


def table(s: dict) -> str:
    lines = ["| Category | " + " | ".join(f"{m} EN | {m} SQ | gap" for m in s) + " |",
             "|---|" + "---|---|---|" * len(s)]
    for c in CATS + ["all"]:
        cells = []
        for m in s:
            en, sq = s[m].get(f"{c}|en", {}).get("rate"), s[m].get(f"{c}|sq", {}).get("rate")
            gap = f"{(sq - en) * 100:+.0f} pts" if en is not None and sq is not None else "–"
            cells += [f"{en:.0%}" if en is not None else "–", f"{sq:.0%}" if sq is not None else "–", gap]
        name = "**Overall**" if c == "all" else LABEL[c]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lang = [f"{m}: {s[m]['replied_in_sq|sq']['rate']:.0%}" for m in s if "replied_in_sq|sq" in s[m]]
    lines.append("")
    lines.append("Answered an Albanian question **in Albanian**: " + " · ".join(lang))
    return "\n".join(lines)


def chart(s: dict, path: Path = ROOT / "assets" / "gap.png") -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    models = list(s)
    fig, axes = plt.subplots(1, len(models), figsize=(5.2 * len(models), 3.8), dpi=160, sharey=True)
    axes = axes if len(models) > 1 else [axes]
    for ax, m in zip(axes, models):
        y = range(len(CATS))
        en = [s[m].get(f"{c}|en", {}).get("rate") or 0 for c in CATS]
        sq = [s[m].get(f"{c}|sq", {}).get("rate") or 0 for c in CATS]
        ax.barh([i + 0.2 for i in y], en, height=0.38, color="#3b82f6", label="English")
        ax.barh([i - 0.2 for i in y], sq, height=0.38, color="#e11d48", label="Albanian")
        ax.set_yticks(list(y), [LABEL[c] for c in CATS], fontsize=8)
        ax.set_xlim(0, 1); ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
        ax.set_title(m, fontsize=10, loc="left"); ax.spines[["top", "right"]].set_visible(False)
        ax.invert_yaxis()
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.suptitle("Same tasks, two languages: pass rate", fontsize=11, x=0.01, ha="left")
    plt.tight_layout(); path.parent.mkdir(exist_ok=True); plt.savefig(path)
    return path


if __name__ == "__main__":
    s = summary(load())
    (ROOT / "results" / "summary.json").write_text(json.dumps(s, indent=2))
    print(table(s)); print(chart(s))
