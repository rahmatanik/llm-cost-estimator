"""Cost maths for LLM usage logs. Prices are always supplied by the caller - nothing is hard-coded."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

PER = 1_000_000


@dataclass(frozen=True)
class Pricing:
    """USD per 1M tokens, per model."""
    models: dict[str, tuple[float, float]]

    def cost(self, model: str, input_tokens: int, output_tokens: int) -> float | None:
        p = self.models.get(model)
        if p is None:
            return None
        return input_tokens / PER * p[0] + output_tokens / PER * p[1]


@dataclass(frozen=True)
class UsageRow:
    model: str
    input_tokens: int
    output_tokens: int
    date: str = ""


@dataclass
class Report:
    total_cost: float = 0.0
    total_input: int = 0
    total_output: int = 0
    by_model: dict[str, dict[str, float]] = field(default_factory=dict)
    by_day: dict[str, float] = field(default_factory=dict)
    unpriced: dict[str, int] = field(default_factory=dict)  # model -> rows that could not be priced


def load_pricing(path: str | Path) -> Pricing:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    models = {}
    for name, p in data["models"].items():
        models[name] = (float(p["input"]), float(p["output"]))
    return Pricing(models)


def _int(v) -> int:
    try:
        return int(float(str(v).replace(",", "").strip() or 0))
    except ValueError:
        return 0


def _row(rec: dict) -> UsageRow | None:
    rec = {str(k).strip().lower(): v for k, v in rec.items()}
    model = str(rec.get("model", "")).strip()
    if not model:
        return None
    # Accept the common field spellings from OpenAI-style and Anthropic-style logs.
    inp = rec.get("input_tokens", rec.get("prompt_tokens", 0))
    out = rec.get("output_tokens", rec.get("completion_tokens", 0))
    date = str(rec.get("date", rec.get("timestamp", "")) or "")[:10]
    return UsageRow(model, _int(inp), _int(out), date)


def read_usage(path: str | Path) -> list[UsageRow]:
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig")
    rows: list[UsageRow] = []
    if p.suffix.lower() in (".jsonl", ".ndjson"):
        for line in text.splitlines():
            if line.strip():
                r = _row(json.loads(line))
                if r:
                    rows.append(r)
    else:
        for rec in csv.DictReader(text.splitlines()):
            r = _row(rec)
            if r:
                rows.append(r)
    return rows


def estimate(rows: Iterable[UsageRow], pricing: Pricing) -> Report:
    rep = Report()
    for r in rows:
        rep.total_input += r.input_tokens
        rep.total_output += r.output_tokens
        cost = pricing.cost(r.model, r.input_tokens, r.output_tokens)
        m = rep.by_model.setdefault(r.model, {"input_tokens": 0, "output_tokens": 0, "cost": 0.0})
        m["input_tokens"] += r.input_tokens
        m["output_tokens"] += r.output_tokens
        if cost is None:
            rep.unpriced[r.model] = rep.unpriced.get(r.model, 0) + 1
            continue
        m["cost"] += cost
        rep.total_cost += cost
        if r.date:
            rep.by_day[r.date] = rep.by_day.get(r.date, 0.0) + cost
    return rep
