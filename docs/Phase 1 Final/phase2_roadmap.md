# Hire Sense — Status & Roadmap (Done in Phase-I · Remaining for Phase-II Mid & Final)

> Single page that answers "what is finished and what is left for semester 2". Written 26 Nov 2026.
> Details: `final_plan.md` (plan + decision log), `results.md` (numbers), `architecture.md` (how it works),
> `work_log.md` (every step taken). **Stack decision (26 Nov, user):** the product is **Python end to end**:
> FastAPI service + a simple, corporate-style web page served by the same service. **No login** and no
> Spring Boot/Java. Phase II extends this same API; it does not replace it.

---

## A. Phase-I implementation status

| # | Deliverable | Where | Evidence |
|---|---|---|---|
| 1 | v2 ranking engine (written for multiple job descriptions): JD parser, chunked dense + BM25 hybrid, requirement-level coverage, structured fit, integrity checks, weighted fusion, grounded explanations | `project/hiresense/` | `architecture.md` §4 |
| 2 | Labelled benchmark: 4 JDs × 100K pool, pooled, 744 graded labels, 2 independent LLM annotators + LLM adjudicator, κw reported | `project/benchmark/labeling/final/qrels.csv` | `results.md` §1 |
| 3 | Baselines (random, BM25, dense, PR-1, old repo) and dev/test split | `project/benchmark/baselines.py` | `results.md` §2 |
| 4 | Weight tuning on dev JDs only; test nDCG@10 0.875 vs BM25 0.459, PR-1 0.427 | `project/hiresense/data_files/weights.json` | `results.md` §2 |
| 5 | Ablations, keyword-stuffing robustness, integrity validation, real-résumé benchmark (17.9K Kaggle), efficiency | `project/benchmark/` | `results.md` §3–7 |
| 6 | **Demo: FastAPI service + recruiter web page (no login)**: paste/upload a JD → what the engine understood → ranked shortlist with requirement fit, score, integrity flags, availability → candidate drawer with evidence, gaps, score breakdown, full profile → CSV export. Two pools (100K synthetic, 17.9K real résumés) | `project/app/` | screenshots in `docs/Phase 1 Final/screenshots/`; `tests/test_api.py` |
| 7 | Unit/API tests (metrics + API) | `project/tests/` | `pytest`: 7 passed |
| 8 | Documentation for hand-over and viva | `docs/Phase 1 Final/` | this folder |

**Still to do by the team for Phase-I (not machine work):** literature review (25–30 verified papers), report
in your own words, PPT, mentor signature. See `human_tasks_and_timeline.md`.

Run the demo:
```bash
cd project && .venv/bin/uvicorn app.api:app --port 8000
# open http://127.0.0.1:8000   (pools build in ~30 s; the header says when they are ready)
# shortcut for presentations: http://127.0.0.1:8000/?sample=0&run=1&open=1
# API docs (auto-generated): http://127.0.0.1:8000/docs
```

---

## B. REMAINING — Phase-II Mid (semester 2, first evaluation)

Goal: turn the demo into a usable portal where jobs and applications persist, real PDF résumés come in, and
the ranking gets one **measured** improvement. Every item has an acceptance test so progress is demonstrable.

| # | Work item | Acceptance criterion (what you show) |
|---|---|---|
| M1 | **Persistence:** SQLite for development, PostgreSQL optional. Tables `jobs`, `candidates`, `applications`, `rankings`, `flags`, `feedback`, accessed through SQLAlchemy | Create a job → restart the server → job and its last ranking are still there |
| M2 | **Job & application API:** `POST/GET /api/jobs`, `POST /api/jobs/{id}/applications` (PDF upload), `GET /api/jobs/{id}/ranking`, `POST /api/jobs/{id}/feedback` | OpenAPI page lists them; API tests cover each endpoint |
| M3 | **PDF résumé intake:** pypdf/pdfplumber → section segmentation (summary, experience, skills, education) → `Candidate` adapter `hiresense/adapters/pdf.py` | Field-extraction accuracy on ≈30 real PDFs (team's own, with consent); report precision/recall per field |
| M4 | **Web page, same simple corporate style, no login:** Jobs list → Job page (JD, applicants, ranked shortlist) → Candidate page; an "Apply" page with a PDF upload form | Screenshots + live demo; works at phone width |
| M5 | **Cross-encoder re-ranker** (ms-marco-MiniLM-L-6-v2) on top-200 | Ablation on the existing benchmark: keep it only if test nDCG@10 improves; report latency cost |
| M6 | **NLI constraint gate** (nli-deberta-v3-small) for location/work mode stated in free text | Ablation as in M5 |
| M7 | **Fixes from Phase-I findings:** (a) BM25 indexes work descriptions only (stuffing fix); (b) redesign or drop `skill_ev` (no test gain); (c) make `overlapping_jobs` informational on real résumés (it fires on 17 % of the Kaggle pool, where concurrent jobs are normal) | Re-run `eval.stuffing_eval` and `eval.experiments ablate`; show before/after |
| M8 | **Human spot-check of labels** (≈50 items, 2 members, after exams) using `benchmark/labeling/review_app.py` | Human–LLM κw reported; removes the "no human verification" limitation |

---

## C. REMAINING — Phase-II Final (semester 2, final evaluation)

| # | Work item | Acceptance criterion |
|---|---|---|
| F1 | **Learned ranking:** LambdaMART (LightGBM) on v2 features, leave-one-JD-out CV; more JDs labelled (target 8–10) | Beats tuned linear fusion under leave-one-JD-out, or report honestly that it does not |
| F2 | **Fine-tuned bi-encoder** on de-duplicated Kaggle résumés (person-level split, no leakage) | Real-résumé benchmark nDCG@10 vs MiniLM baseline (0.707) |
| F3 | **Recruiter feedback loop:** shortlist/reject buttons → `feedback` table → exported as new qrels | Feedback appears in qrels; one re-tuning cycle shown |
| F4 | **Fairness audit:** score distributions by education tier and location; check no protected attribute is used | Table + discussion in report |
| F5 | **Interview-question helper:** questions generated only from the candidate's evidenced gaps (LLM, grounded, optional) | Examples in report; clearly marked as assistive |
| F6 | **Packaging:** `requirements.txt`/Dockerfile, one-command start, README | Fresh machine runs the demo from the README |
| F7 | **Research paper / final report** with all ablations | Draft to mentor |

Out of scope (decided): login/accounts, payments, Spring Boot/Java, React build tooling. If a login is ever
required, add it as a FastAPI dependency later without changing the engine.

---

## D. Architecture for Phase II (same Python stack)

```mermaid
flowchart LR
    UI[Recruiter web page<br/>plain HTML/CSS/JS, no login] --> API[FastAPI service<br/>project/app/api.py]
    APPLY[Apply page<br/>PDF upload] --> API
    API --> DB[(SQLite / PostgreSQL<br/>jobs · candidates · applications<br/>rankings · flags · feedback)]
    API --> ENG[hiresense engine]
    API --> PDF[PDF parser → Candidate] --> ENG
    ENG --> CE[Cross-encoder re-rank<br/>top-200, if ablation wins]
    DB --> LTR[LambdaMART on labels<br/>+ recruiter feedback]
```
