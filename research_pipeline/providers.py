"""Company data providers. Only an offline fixture provider is implemented."""
import json
from pathlib import Path


class NotConfigured(RuntimeError):
    """Raised when a live provider is requested. Live providers are intentionally not implemented."""


class Provider:
    name = "base"

    def lookup(self, domain: str) -> dict | None:  # pragma: no cover - interface
        raise NotImplementedError


class FixtureProvider(Provider):
    """Reads synthetic company records from a local JSON file. Never touches the network."""

    name = "fixture"

    def __init__(self, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.fixture_note = data.get("_note", "")
        self.records = {r["domain"]: r for r in data["companies"]}

    def lookup(self, domain):
        return self.records.get(domain)


class LiveProvider(Provider):
    """Placeholder so the extension point is visible. It does nothing and always refuses."""

    name = "live"

    def __init__(self, *a, **k):
        raise NotConfigured("No live provider is implemented in this repository. Use --provider fixture.")


def get_provider(name, fixtures_path):
    if name == "fixture":
        return FixtureProvider(fixtures_path)
    raise NotConfigured(f"Unknown or unavailable provider: {name!r}. Only 'fixture' is implemented.")
