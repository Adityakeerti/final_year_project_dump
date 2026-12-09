# Hire Sense

Hire Sense is a final-year project that ranks candidates against a job description. The Phase I demo shows the parsed requirements, a ranked shortlist, candidate explanations, integrity flags, and CSV export.

## Run the demo

From `project/`, install the dependencies in the virtual environment if needed.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.api:app --port 8000
```

Open [the local demo](http://127.0.0.1:8000). The shipped sample jobs cover both candidate pools. The first run needs access to the MiniLM checkpoint unless it is already cached locally.

The local data files live under `dataset/`, which is excluded from Git.

| Path | Contents |
|---|---|
| `dataset/synthetic/` | Original India Runs Data and AI Challenge bundle, including `candidates.jsonl` |
| `dataset/resumes/` | Extracted CSVs from Kaggle's *Resume Dataset – Structured* |
| `dataset/cache/` | Generated candidate and embedding caches |
| `dataset/archive/` | Source archives and historical screenshots |

## Project layout

| Folder | Purpose |
|---|---|
| `app/` | FastAPI service and recruiter page |
| `hiresense/` | Candidate adapters, job parsing, ranking, and the published weights |
| `benchmark/` | Evaluation scripts, saved runs, frozen labels, and the PR-1 baseline |
| `tests/` | API and ranking metric tests |

## Check the Phase I results

```bash
.venv/bin/python -m pytest -q tests
.venv/bin/python -m benchmark.experiments evaluate
.venv/bin/python -m benchmark.experiments ablate
```

Evaluation reads the saved runs and final labels, so it can run without the raw candidate datasets. The old hackathon comparison uses the submitted 100-row S4 run saved in `benchmark/runs/`.

To reproduce the published weight search, pass `--qrels benchmark/labeling/final/tuning_qrels.csv` to `benchmark.experiments tune`. It uses the 710 labels available at tuning time and writes `hiresense/data_files/weights.json`. Evaluation uses the full set of 744 final labels. Rebuilding the synthetic rankings uses the original JD1 text in `dataset/synthetic/benchmark_jd1.md`. The demo shows a copy with neutral wording.

For the study dump, see the [synthetic benchmark results](benchmark/results/synthetic_results.md), [ablations](benchmark/results/ablations.md), and [label agreement report](benchmark/labeling/final/agreement.md). The full Phase I findings and runbook live in the workspace’s `docs/Phase 1 Final/` folder.

[MIT License](LICENSE)
