"""Optional AI adapter layer.

Nothing here calls an AI service. Adapters are transparent: every AI-derived value is stored in its
own field with `ai_generated=true`, the adapter name and `needs_review=true`.

- NullAdapter: default. Produces nothing.
- RuleAdapter: deterministic keyword rules (not AI; shown so the interface can be tested offline).
- ReplayAdapter: reads outputs that someone else already produced (for example by pasting a model's
  answers into a JSONL file) and attaches them. The pipeline does not call a model.
"""
import json
from pathlib import Path


class Adapter:
    name = "base"

    def classify(self, record: dict) -> dict | None:  # pragma: no cover - interface
        raise NotImplementedError


class NullAdapter(Adapter):
    name = "none"

    def classify(self, record):
        return None


class RuleAdapter(Adapter):
    name = "rules"
    KEYWORDS = {
        "logistics software": ("logistics", "freight", "supply chain", "shipping"),
        "data services": ("data", "analytics", "research"),
        "retail technology": ("retail", "e-commerce", "store"),
    }

    def classify(self, record):
        text = (record.get("description") or "").lower()
        for label, words in self.KEYWORDS.items():
            if any(w in text for w in words):
                return {"segment": label, "basis": "keyword match in description"}
        return None


class ReplayAdapter(Adapter):
    """Attach previously recorded outputs, keyed by domain, from a JSONL file."""

    name = "replay"

    def __init__(self, path):
        self.items = {}
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                obj = json.loads(line)
                self.items[obj["domain"]] = obj

    def classify(self, record):
        obj = self.items.get(record["domain"])
        if not obj:
            return None
        return {"segment": obj["segment"], "basis": obj.get("basis", "recorded output; no basis given")}


def get_adapter(name, replay_path=None):
    if name in (None, "none"):
        return NullAdapter()
    if name == "rules":
        return RuleAdapter()
    if name == "replay":
        if not replay_path:
            raise ValueError("--ai replay needs --ai-file")
        return ReplayAdapter(replay_path)
    raise ValueError(f"Unknown adapter {name!r}. Available: none, rules, replay")
