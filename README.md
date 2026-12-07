# AI-Assisted Lead Research Pipeline

A small, reproducible company-research pipeline that runs **fully offline** on synthetic data. It shows how to structure a research workflow so every value has a source, a date and a review flag, and so any AI-derived value is clearly labelled instead of mixed in.

> **Privacy and honesty limits**
> - Fixtures are invented companies on reserved `.example` domains. No client data, no personal data.
> - The code makes **no network calls**, calls **no AI service**, scrapes nothing and sends no email.
> - There is no live provider. `--provider live` is refused on purpose.
> - Nothing here verifies an email address or proves a company fact. A `found` status only means "present in the fixture file".

```mermaid
flowchart LR
  A[seeds.csv] --> B[Normalise domains]
  B --> C{Valid?}
  C -- no --> X[Rejected, logged]
  C -- yes --> D{Duplicate?}
  D -- yes --> Y[Deduplicated, logged]
  D -- no --> E[Provider lookup<br/>fixture only]
  E -- no record --> Z[not_found<br/>nothing guessed]
  E -- record --> F[Optional adapter<br/>none / rules / replay]
  F --> G[01-research.csv<br/>source, date, review flag]
  G --> H[manifest.json + audit.jsonl]
```

## Quickstart

Python 3.10+, standard library only.

```bash
python -m research_pipeline run --input data/seeds.csv --out runs/demo --run-id demo
python -m research_pipeline run --input data/seeds.csv --out runs/demo2 --ai replay --ai-file data/ai-replay.jsonl
python -m unittest discover -s tests -t . -v
```

Each run writes `00-input.csv` (byte copy of the input), `01-research.csv`, `audit.jsonl` and `manifest.json` (input SHA-256, counts, adapter used). A run directory is never reused.

## Adapters

| Adapter | What it does | Marked as AI? |
|---|---|---|
| `none` (default) | Adds nothing | n/a |
| `rules` | Deterministic keyword rules on the description | No (`segment_ai_generated=no`) |
| `replay` | Attaches outputs someone already produced and saved to a JSONL file | Yes, and `needs_review=yes` |

No adapter calls a model. If you later write one that does, the interface in `research_pipeline/ai.py` keeps the output separate from sourced facts and flagged for review. That extension is not included or tested here.

## Layout

- `research_pipeline/` domain normalisation, providers, adapters, pipeline, CLI
- `data/` synthetic seeds, fixture companies, a sample replay file
- `tests/` 17 unit and end-to-end tests (reproducibility, dedupe, refusal to overwrite, no-network check)

## Known limits

- Only fixture data exists, so results say nothing about real companies.
- The `replay` file is hand-written sample text, not real model output.
- Not related to the `lead_qa` cleaning tool in `data-cleaning-quality-check`; this repo covers the research step, not list cleaning.

MIT licence. Part of the [B2B Lead Warriors portfolio](https://tazmir5566.github.io/tazmir5566/).
