# GrainGuard

A field keeps its name after a migration. Its meaning changes. Yesterday a row represented a claim. Today it represents one service line, with the full claim payment copied onto every line. The dashboard still runs.

GrainGuard checks field mappings against what each row represents. It searches a catalog, chooses a plausible source or asks for clarification, then tests a proposed migration against a previous snapshot. The example uses invented claims and whole US dollars. No employer data is included.

**Status.** This repository contains a trained local comparison model, reproducible synthetic data, a working Python demo and tooling for a separate Adaption run. An Adaption-trained checkpoint and results must be supplied independently. See [the workflow](docs/ADAPTION.md).

## Run the demo

Clone this repository or extract the project archive. Open the GrainGuard folder in VS Code. Use Python 3.11 or 3.12. On Windows, double-click RUN_DEMO.bat or run the command below in the VS Code terminal.

```powershell
python app.py
```

Open [the local review](http://127.0.0.1:8765/) if the browser does not open. Use Ctrl+C to stop. No database connection, pip installation or API key is needed for this mode. If port 8765 is occupied, run `python app.py --port 8770`. Opening viewer.html directly skips the Python server.

## Show the problem in 60 seconds

1. Choose **Before migration** and **Claim total**. One row represents one claim. The approved snapshot totals $320.
2. Choose **After migration**. The column still exists in the same table. One row now represents one service line. The reused query produces $600, an 87.5% overstatement.
3. Choose **Field only** and expand **All exact name matches**. The catalog lists four locations, including a retired one. With no meaning specified, the system asks for context. Switch between **Service line** and **Claim total**. The same name should yield different mappings.
4. Show why `SUM(DISTINCT paid_amount)` gives $200. Two different claims each paid $120. The replacement `finance.settlement.net_paid_usd` restores $320 across three claim IDs. Inspect the SQL.
5. Tick **Move $10 between two claims**. The total stays at $320. Two IDs now disagree, so the migration is blocked.
6. Show **Missing field**. No invented path should appear.

The SQL panel always audits the settlement alternative for the synthetic paid_amount migration. It is separate from the current search response. The demo never writes to a warehouse. Use a like-for-like population, time window, currency and business definition before comparing snapshots in real work.

## How it works

| Stage | Implementation | Responsibility |
| --- | --- | --- |
| Catalog lookup | engine.py | Preserve every exact case-insensitive field name hit, expand common aliases and shortlist up to four candidates by token overlap, lifecycle and description. |
| Selection | local.py or hf_eval.py | Select one of A–D, ask for context with ASK, or decline with NONE. Only catalog paths can become recommendations. |
| Verification | engine.py and reconcile.py | Veto retired fields, risky repeated totals and some explicit conflicts. Run fixed SQLite checks on the demo or compare authorized CSV snapshots separately. |
| Review | app.py and viewer.html | Show the raw model choice, candidate evidence and final review status. A person controls any migration. |

This is a three-stage workflow with one learned decision stage. The lookup and verifier are deterministic tools. Calling them three autonomous AI agents would overstate the implementation. The app uses the local model unless a checkpoint is selected. Missing descriptions take the conservative lookup-only path. Fewer than four plausible candidates trigger manual review. More than four can cause retrieval misses. No factual conclusion about the rest of a warehouse follows from NONE.

## Try other data locally

Export only the metadata the reviewer is permitted to see. Use the columns `path,grain,definition,state` as shown in data/catalog.csv. Each path must be unique. Lifecycle must be current or retired. The intended files contain reviewed, single-line metadata. The sample CSV is a catalog export, not a live connector. Use only synthetic files for public demonstrations.

```powershell
python app.py --catalog data/catalog.csv
python reconcile.py data/old.csv data/new.csv
python reconcile.py data/old.csv data/repeated.csv
python reconcile.py data/old.csv data/shifted.csv
```

The first comparison passes. The other two exit with code 1 to signal a block. For custom measures use `--old-key customer_id,month --new-key client_id,month --old-value gross_amount --new-value gross_usd` if the names really represent the same metric and units. Blank keys, empty files and invalid decimals fail. The comparison requires unique row keys, reports missing or extra keys and compares values exactly. Do not use it for intended changes in granularity or rounding without first defining the correct transformation. Keep private snapshots outside the repository.

## Reproduce the local results

The saved local model and tests need only the standard library.

```powershell
python -m unittest -v
python scoring.py artifacts/overlap_test.jsonl artifacts/local_test.jsonl
python scoring.py artifacts/overlap_stress.jsonl artifacts/local_stress.jsonl --split stress
```

For a fresh fit, install the optional local training dependencies in a clean environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe dataset.py
.\.venv\Scripts\python.exe stress.py
.\.venv\Scripts\python.exe train.py --evaluate dev test stress
.\.venv\Scripts\python.exe -m unittest -v
```

The fitter trains a logistic regression on candidate relevance and a shallow decision tree on out-of-fold rank scores and evidence features. The training folds are grouped by business domain. JSON weights are in artifacts/local_model.json. The baseline counts overlapping normalized words, ignores retired options, asks on ties and returns NONE for zero overlap. It struggles to reject an attractive wrong field. Both methods see the identical four supplied candidates. Neither metric measures whole-catalog recall or a comparison with the Qwen base model.

| Split | Examples | Token overlap | Local model | Wrong field selections, overlap → local |
| --- | ---: | ---: | ---: | ---: |
| Development | 180 | 124/180 (68.89%) | 177/180 (98.33%) | 19 → 0 |
| Held-out domains | 270 | 176/270 (65.19%) | 243/270 (90.00%) | 24 → 8 |
| Conversational diagnostic | 30 | 10/30 (33.33%) | 9/30 (30.00%) | 10 → 0 |

The local model chose an actual column on only 2 of 30 conversational cases. Its zero incorrect field selections there reflect heavy abstention. Do not quote the 90% figure as enterprise accuracy. The evaluation reuses underlying task templates across domains. [Read the data card](docs/DATA.md) before interpreting results.

## Next experiment

Use the same unseen prompts with the unmodified base model and the exported Adaption checkpoint. Add analyst-written paraphrases to training via a separate development exercise. Record both mistakes and abstentions on fresh questions. Collect adjudicated warehouse examples only with permission. A useful future pilot measures time to a verified mapping and incorrect automatic mappings on an unseen catalog.

## Files

- data/GrainGuard_SingleLine.csv contains the 1,800 examples formatted for the Adaption uploader. The original data/GrainGuard_train.jsonl uses multiline prompts with the same labels. Use one version only.
- docs/ADAPTION.md covers the platform, local inference and publishing.
- evaluation_colab.ipynb is an optional GPU workflow for the base model and exported weights. It requires external packages and model downloads.
- data/proof.sql and engine.py contain the fixed demonstration and actual check queries.
- artifacts/ stores local results and open, readable comparison weights.
