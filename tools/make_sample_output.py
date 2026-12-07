"""Regenerates docs/sample-output.svg from this repository's own code and synthetic data (no network, no randomness)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.brand_svg import sample_output  # noqa: E402

import tempfile

from research_pipeline.ai import NullAdapter
from research_pipeline.pipeline import run
from research_pipeline.providers import FixtureProvider


def data():
    with tempfile.TemporaryDirectory() as t:
        m = run(ROOT / "data/seeds.csv", t + "/run", FixtureProvider(ROOT / "data/fixtures/companies.json"), NullAdapter(), run_id="svg", today="2026-12-08")
    c = m["counts"]
    return dict(title="Pipeline run summary", source_note="fixture provider, no AI adapter",
                stats=[("Input rows", c["input"]), ("Found in fixture", c["found"]), ("Not found (nothing guessed)", c["not_found"]), ("Rejected or duplicate", c["invalid_domain"] + c["duplicate"])],
                bars=[("Found", c["found"]), ("Not found", c["not_found"]), ("Duplicate domain", c["duplicate"]), ("Invalid domain", c["invalid_domain"])], bars_title="What happened to each input row")


def build():
    return sample_output(**data())


if __name__ == "__main__":
    (ROOT / "docs" / "sample-output.svg").write_text(build(), encoding="utf-8")
    print("wrote docs/sample-output.svg")
