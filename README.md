# AI-Assisted Lead Research Pipeline

<!-- brand:cover -->
![Cover graphic for AI-Assisted Lead Research Pipeline: navy background, the B2B Lead Warriors name in teal and a small network of connected points](docs/cover.svg)
<!-- /brand:cover -->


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
- `tests/` 17 unit and end-to-end tests plus 6 branding and sample-output tests (reproducibility, dedupe, refusal to overwrite, no-network check)

## Known limits

- Only fixture data exists, so results say nothing about real companies.
- The `replay` file is hand-written sample text, not real model output.
- Not related to the `lead_qa` cleaning tool in `data-cleaning-quality-check`; this repo covers the research step, not list cleaning.

MIT licence. Part of the [B2B Lead Warriors portfolio](https://tazmir5566.github.io/tazmir5566/).

<!-- brand:start -->
## Business problem

Research done in a hurry mixes sourced facts with guesses, and nobody can reproduce how a list was built.

## Approach

An offline pipeline: normalise and deduplicate domains, look each one up in a provider, keep source and date on every value, and keep any AI-derived value in separate, review-flagged fields.

## Sample output (demo)

![Demo output chart for AI-Assisted Lead Research Pipeline on synthetic data: pipeline run summary, with the figures listed in the table below](docs/sample-output.svg)

The same figures as text (demo, synthetic data; produced by this repository's code, fixture provider, no AI adapter):

| Measure | Value |
| --- | --- |
| Input rows | 8 |
| Found in fixture | 5 |
| Not found (nothing guessed) | 1 |
| Rejected or duplicate | 2 |
| What happened to each input row: Found | 5 |
| What happened to each input row: Not found | 1 |
| What happened to each input row: Duplicate domain | 1 |
| What happened to each input row: Invalid domain | 1 |

Regenerate the image with `python -m tools.make_sample_output`; a test fails if the committed image no longer matches what the code produces.

## Features

- Reproducible runs: input hash, manifest, audit log; a run folder is never reused
- Fixture provider only; a live provider is refused on purpose
- Optional adapters: none, rule-based, or replay of saved outputs (labelled AI-generated, needs review)
- Companies not found stay blank; nothing is guessed

## Test evidence

- Command: `python -m unittest discover -s tests -t . -v`
- 23 automated tests, all passing in a local run on December 8, 2026. The same command runs in GitHub Actions on every push.
- Included: tests that check the sample-output image is reproducible from the code, the cover is accessible, and the README keeps its business links.
- Limitation: Fixture data only. No network calls, no AI service calls, no email verification or sending.

## Client benefits

- Anyone can re-run the process and get the same file
- AI-assisted suggestions are visible and never pass as sourced facts
- Rejected, duplicate and not-found rows are listed, not silently dropped

These describe what the method provides on a sample, not results achieved for any client.

## Work with me

Need lead research, data cleaning or CRM-ready enrichment done carefully? [B2B Lead Warriors](https://www.b2bleadwarriors.com/) · [Contact](https://www.b2bleadwarriors.com/contact/) · [Upwork profile](https://www.upwork.com/freelancers/tazmirleadgenerationdatamining)

Upwork figures as of December 8, 2026, from an account screenshot provided by Tazmir Hossain: Top Rated Plus, 99% Job Success, $200K+ earned, 680+ total jobs (all contracts, not only completed ones), 17,500+ hours. This repository is a demonstration on synthetic data, not client work.
<!-- /brand:end -->
