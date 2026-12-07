import argparse
import json
import sys

from .ai import get_adapter
from .pipeline import run
from .providers import NotConfigured, get_provider


def main(argv=None):
    p = argparse.ArgumentParser(prog="research_pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run the offline pipeline")
    r.add_argument("--input", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--run-id", default="run")
    r.add_argument("--provider", default="fixture")
    r.add_argument("--fixtures", default="data/fixtures/companies.json")
    r.add_argument("--ai", default="none", help="none | rules | replay")
    r.add_argument("--ai-file", default=None)
    a = p.parse_args(argv)
    try:
        prov = get_provider(a.provider, a.fixtures)
        ad = get_adapter(a.ai, a.ai_file)
        m = run(a.input, a.out, prov, ad, run_id=a.run_id)
    except (NotConfigured, ValueError, FileExistsError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(m["counts"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
