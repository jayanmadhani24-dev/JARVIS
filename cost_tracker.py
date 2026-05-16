"""API spend tracking — logs Claude tokens, DALL-E images, Whisper audio."""

import json
import logging
from datetime import datetime, date
from pathlib import Path

import config

logger = logging.getLogger(__name__)

COSTS_FILE = config.MEMORY_DIR / "api_costs.json"

# Pricing per 1M tokens (USD) or per call
PRICING: dict = {
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "claude-opus-4-7": {"input": 15.00, "output": 75.00},
    "claude-haiku-4-5-20251001": {"input": 0.25, "output": 1.25},
    "dall-e-3-standard": 0.040,   # per image
    "dall-e-3-hd": 0.080,
    "whisper": 0.006,             # per minute
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "o1": {"input": 15.00, "output": 60.00},
    "o1-mini": {"input": 1.10, "output": 4.40},
}


def _load() -> list[dict]:
    if COSTS_FILE.exists():
        try:
            return json.loads(COSTS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def _save(records: list[dict]) -> None:
    tmp = COSTS_FILE.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(COSTS_FILE)
    except Exception as e:
        logger.warning("Could not save costs: %s", e)


def log_claude_usage(model: str, input_tokens: int, output_tokens: int) -> None:
    """Record a Claude API call."""
    pricing = PRICING.get(model)
    if pricing is None:
        logger.warning("Unknown model '%s' in cost tracker; using default pricing.", model)
        pricing = {"input": 3.00, "output": 15.00}
    cost = (input_tokens * pricing["input"] + output_tokens * pricing["output"]) / 1_000_000
    records = _load()
    records.append({
        "ts": datetime.now().isoformat(),
        "type": "claude",
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": round(cost, 6),
    })
    _save(records)


def log_image_gen(model: str = "dall-e-3-standard") -> None:
    """Record a DALL-E image generation."""
    cost = PRICING.get(model, 0.040)
    records = _load()
    records.append({
        "ts": datetime.now().isoformat(),
        "type": "image",
        "model": model,
        "cost_usd": cost,
    })
    _save(records)


def log_whisper(minutes: float) -> None:
    """Record Whisper transcription."""
    cost = minutes * PRICING["whisper"]
    records = _load()
    records.append({
        "ts": datetime.now().isoformat(),
        "type": "whisper",
        "minutes": minutes,
        "cost_usd": round(cost, 6),
    })
    _save(records)


def _sum_records(records: list[dict]) -> float:
    return sum(r.get("cost_usd", 0) for r in records)


def cost_today() -> str:
    today = date.today().isoformat()
    records = [r for r in _load() if r.get("ts", "").startswith(today)]
    total = _sum_records(records)
    return f"Today's API spend: ${total:.4f} ({len(records)} calls)"


def cost_month() -> str:
    month = date.today().strftime("%Y-%m")
    records = [r for r in _load() if r.get("ts", "").startswith(month)]
    total = _sum_records(records)
    return f"This month's API spend: ${total:.4f} ({len(records)} calls)"


def cost_total() -> str:
    records = _load()
    total = _sum_records(records)
    return f"Total API spend: ${total:.4f} ({len(records)} calls)"


def cost_top(n: int = 5) -> str:
    records = sorted(_load(), key=lambda r: r.get("cost_usd", 0), reverse=True)[:n]
    if not records:
        return "No cost records yet."
    lines = [f"Top {n} most expensive calls:"]
    for r in records:
        lines.append(f"  {r['ts'][:16]} | {r.get('model','?')} | ${r['cost_usd']:.4f}")
    return "\n".join(lines)
