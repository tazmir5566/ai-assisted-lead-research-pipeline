import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .domains import normalize_domain

FIELDS = ["domain", "company_name", "hq_city", "hq_country", "employee_band", "description",
          "source_type", "source_ref", "retrieved_on", "status", "segment", "segment_ai_generated",
          "segment_adapter", "segment_basis", "needs_review", "notes"]


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_seeds(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows or "domain" not in rows[0]:
        raise ValueError("input CSV needs a 'domain' column")
    return rows


def run(input_path, out_dir, provider, adapter, run_id=None, today=None):
    out = Path(out_dir)
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"{out} is not empty; refusing to overwrite a previous run")
    out.mkdir(parents=True, exist_ok=True)
    today = today or datetime.now(timezone.utc).date().isoformat()
    seeds = read_seeds(input_path)
    (out / "00-input.csv").write_bytes(Path(input_path).read_bytes())
    audit = []

    def log(event, **kw):
        audit.append({"event": event, **kw})

    seen, rows, counts = set(), [], {"input": len(seeds), "invalid_domain": 0, "duplicate": 0,
                                     "not_found": 0, "found": 0, "ai_suggested": 0}
    for s in seeds:
        raw = s.get("domain", "")
        d = normalize_domain(raw)
        if d is None:
            counts["invalid_domain"] += 1
            log("rejected", raw=raw, reason="not a valid domain")
            continue
        if d in seen:
            counts["duplicate"] += 1
            log("deduplicated", domain=d, raw=raw)
            continue
        seen.add(d)
        rec = provider.lookup(d)
        if rec is None:
            counts["not_found"] += 1
            rows.append({"domain": d, "status": "not_found", "needs_review": "no",
                         "notes": f"No record in provider '{provider.name}'. Nothing was guessed."})
            log("not_found", domain=d, provider=provider.name)
            continue
        counts["found"] += 1
        row = {k: rec.get(k, "") for k in ("company_name", "hq_city", "hq_country", "employee_band", "description")}
        row.update(domain=d, source_type=rec.get("source_type", "fixture"), source_ref=rec.get("source_ref", ""),
                   retrieved_on=rec.get("retrieved_on", today), status="found", needs_review="no", notes="")
        suggestion = adapter.classify({**rec, "domain": d})
        if suggestion:
            counts["ai_suggested"] += 1
            row.update(segment=suggestion["segment"], segment_ai_generated="yes" if adapter.name == "replay" else "no",
                       segment_adapter=adapter.name, segment_basis=suggestion["basis"],
                       needs_review="yes")
            log("segment_suggested", domain=d, adapter=adapter.name)
        rows.append(row)
    with open(out / "01-research.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    with open(out / "audit.jsonl", "w", encoding="utf-8") as f:
        for a in audit:
            f.write(json.dumps(a, sort_keys=True) + "\n")
    manifest = {"run_id": run_id or "run", "date": today, "provider": provider.name, "ai_adapter": adapter.name,
                "input_sha256": _sha256(input_path), "counts": counts,
                "statement": "Offline run. No network calls, no AI service calls, no emails verified or sent."}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return manifest
