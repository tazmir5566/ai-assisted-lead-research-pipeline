import csv
import json
import tempfile
import unittest
from pathlib import Path

from research_pipeline.ai import NullAdapter, ReplayAdapter, RuleAdapter, get_adapter
from research_pipeline.__main__ import main
from research_pipeline.domains import normalize_domain
from research_pipeline.pipeline import run
from research_pipeline.providers import FixtureProvider, NotConfigured, get_provider

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "data/fixtures/companies.json"
SEEDS = ROOT / "data/seeds.csv"


def read(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Domains(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_domain("https://www.Example.COM/path?x=1"), "example.com")
        self.assertEqual(normalize_domain("sub.example.org."), "sub.example.org")

    def test_rejects(self):
        for bad in ("", "not a domain", "localhost", "a..b.com", "-x.com", "http://"):
            self.assertIsNone(normalize_domain(bad), bad)


class Providers(unittest.TestCase):
    def test_fixture(self):
        p = FixtureProvider(FIX)
        self.assertEqual(p.lookup("brightcart.example")["company_name"], "BrightCart")
        self.assertIsNone(p.lookup("missing.example"))

    def test_live_refused(self):
        with self.assertRaises(NotConfigured):
            get_provider("live", FIX)
        with self.assertRaises(NotConfigured):
            get_provider("clearbit", FIX)


class Adapters(unittest.TestCase):
    def test_null_and_rules(self):
        self.assertIsNone(NullAdapter().classify({"description": "x"}))
        self.assertEqual(RuleAdapter().classify({"description": "Freight software"})["segment"], "logistics software")
        self.assertIsNone(RuleAdapter().classify({"description": "Craft projects"}))

    def test_replay(self):
        a = ReplayAdapter(ROOT / "data/ai-replay.jsonl")
        self.assertEqual(a.classify({"domain": "quietmeadow-labs.example"})["segment"], "data services")
        self.assertIsNone(a.classify({"domain": "other.example"}))

    def test_unknown_adapter_and_missing_file(self):
        with self.assertRaises(ValueError):
            get_adapter("gpt")
        with self.assertRaises(ValueError):
            get_adapter("replay")


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "run"

    def tearDown(self):
        self.tmp.cleanup()

    def test_counts_and_outputs(self):
        m = run(SEEDS, self.out, FixtureProvider(FIX), NullAdapter(), run_id="t", today="2026-12-08")
        self.assertEqual(m["counts"], {"input": 8, "invalid_domain": 1, "duplicate": 1, "not_found": 1,
                                       "found": 5, "ai_suggested": 0})
        rows = read(self.out / "01-research.csv")
        self.assertEqual(len(rows), 6)  # 5 found + 1 not_found
        nf = [r for r in rows if r["status"] == "not_found"][0]
        self.assertEqual(nf["domain"], "unknown-co.example")
        self.assertEqual(nf["company_name"], "")  # nothing guessed
        self.assertTrue((self.out / "00-input.csv").exists())
        self.assertEqual((self.out / "00-input.csv").read_bytes(), SEEDS.read_bytes())

    def test_audit_log_records_rejections(self):
        run(SEEDS, self.out, FixtureProvider(FIX), NullAdapter())
        events = [json.loads(l)["event"] for l in (self.out / "audit.jsonl").read_text().splitlines()]
        self.assertEqual(sorted(set(events)), ["deduplicated", "not_found", "rejected"])

    def test_ai_output_flagged_for_review(self):
        run(SEEDS, self.out, FixtureProvider(FIX), ReplayAdapter(ROOT / "data/ai-replay.jsonl"))
        rows = {r["domain"]: r for r in read(self.out / "01-research.csv")}
        r = rows["quietmeadow-labs.example"]
        self.assertEqual((r["segment"], r["segment_ai_generated"], r["needs_review"], r["segment_adapter"]),
                         ("data services", "yes", "yes", "replay"))
        self.assertEqual(rows["brightcart.example"]["segment"], "")

    def test_rule_adapter_is_not_labelled_ai(self):
        run(SEEDS, self.out, FixtureProvider(FIX), RuleAdapter())
        r = {x["domain"]: x for x in read(self.out / "01-research.csv")}["northwind-freight.example"]
        self.assertEqual(r["segment_ai_generated"], "no")
        self.assertEqual(r["segment_adapter"], "rules")

    def test_refuses_to_overwrite_run(self):
        run(SEEDS, self.out, FixtureProvider(FIX), NullAdapter())
        with self.assertRaises(FileExistsError):
            run(SEEDS, self.out, FixtureProvider(FIX), NullAdapter())

    def test_reproducible(self):
        o2 = Path(self.tmp.name) / "run2"
        run(SEEDS, self.out, FixtureProvider(FIX), NullAdapter(), run_id="a", today="2026-12-08")
        run(SEEDS, o2, FixtureProvider(FIX), NullAdapter(), run_id="a", today="2026-12-08")
        for n in ("01-research.csv", "audit.jsonl", "manifest.json"):
            self.assertEqual((self.out / n).read_bytes(), (o2 / n).read_bytes(), n)

    def test_manifest_has_hash_and_statement(self):
        m = run(SEEDS, self.out, FixtureProvider(FIX), NullAdapter())
        self.assertEqual(len(m["input_sha256"]), 64)
        self.assertIn("No network calls", m["statement"])

    def test_bad_input(self):
        bad = Path(self.tmp.name) / "bad.csv"
        bad.write_text("name\nx\n")
        with self.assertRaises(ValueError):
            run(bad, self.out, FixtureProvider(FIX), NullAdapter())


class Cli(unittest.TestCase):
    def test_cli_ok_and_live_refused(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(main(["run", "--input", str(SEEDS), "--out", str(Path(t) / "o"), "--fixtures", str(FIX)]), 0)
            self.assertEqual(main(["run", "--input", str(SEEDS), "--out", str(Path(t) / "o2"), "--provider", "live"]), 2)
            self.assertEqual(main(["run", "--input", str(SEEDS), "--out", str(Path(t) / "o"), "--fixtures", str(FIX)]), 2)


class NoNetwork(unittest.TestCase):
    def test_no_network_imports(self):
        for p in (ROOT / "research_pipeline").glob("*.py"):
            src = p.read_text()
            for bad in ("import socket", "urllib.request", "import requests", "http.client", "import smtplib"):
                self.assertNotIn(bad, src, f"{p.name}: {bad}")


if __name__ == "__main__":
    unittest.main()
