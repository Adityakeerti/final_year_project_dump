# Work Log — everything done so far (AI-assisted, Claude Code)

> Chronological record of what was built, run, found and decided. File paths are relative to
> `FinalYear Project/`. Disclose AI assistance in the report (guideline §9).

## Day 1 — Thu 26 Nov 2026

### A. Audit (morning)
| # | What | Result |
|---|---|---|
| 1 | Read all PR-1 docs (`docs/Till Phase 1 Mid/`), PR-1 code (`project/benchmark/pr1`), old repo (the historical hackathon repository) | Summary of idea + implementation status |
| 2 | Ran PR-1 on the sample, analysed its CSV | Top-10 for Senior AI Engineer included Frontend/Java/.NET; #13 Mechanical Engineer, #14 HR Manager |
| 3 | Root-caused PR-1 failures | JD 1,514 words vs MiniLM 256-token limit (only company intro embedded); semantic sd 0.034; BM25 min-max per pool; YoE 5–9 hard-coded; fraud rule reading a non-existent field; 0/50 flagged although the report claimed fraud was penalised |
| 4 | Ran PR-1 fraud detector on 100K | 46 flagged vs ~80 honeypots stated by the dataset README |
| 5 | Audited old repo | Good ideas but `config.py` hard-codes the synthetic dataset JD (skills, firms, cities, YoE) → works for one JD only |
| 6 | Read the Phase-I Final guideline PDF | Required chapters, dataset/baseline/metric requirements, prototype demo, own-words rule |
| 7 | Profiled datasets | synthetic 100K synthetic; Kaggle dataset2 every résumé ×3 (17.9K unique); dataset3 leaks role into text |

### B. Plan
| # | What | File |
|---|---|---|
| 8 | Wrote the master plan (phases, architecture, labelling protocol, evaluation, 10-day schedule, decision log) | `docs/Phase 1 Final/final_plan.md` |

### C. Engine v2 (written from scratch; old repo used only for ideas)
| # | Component | File | Notes |
|---|---|---|---|
| 9 | Common data model | `project/hiresense/schema.py` | Candidate, Experience, Skill, Signals, JobSpec |
| 10 | Synthetic dataset adapter | `project/hiresense/adapters/synthetic.py` | maps assessment scores from the correct field |
| 11 | Kaggle adapter + de-duplication | `project/hiresense/adapters/kaggle_structured.py` | 54,933 → 17,938 unique; date parser for 10+ formats |
| 12 | Cached loaders | `project/hiresense/data.py` | 100K load cached (pickle) |
| 13 | Skill vocabulary | `project/hiresense/jd/vocab.py` → `data_files/skills_vocab.json` | 1,652 skills; generic English words removed with word-frequency filter |
| 14 | JD parser | `project/hiresense/jd/parser.py` | sections (must/nice/duty/not/ideal), YoE, location, work mode, notice; filler/logistics filtering; tested on 4 JDs |
| 15 | Chunker | `project/hiresense/text.py` | narrative-first evidence chunks |
| 16 | BM25 (sparse) | `project/hiresense/retrieval/bm25.py` | 100K indexed in ~13 s |
| 17 | Dense encoder + unique-text cache | `project/hiresense/retrieval/dense.py` | 8,922 unique chunks for 100K candidates |
| 18 | Structured fit | `project/hiresense/scoring/structured.py` | skill evidence, experience fit, constraints |
| 19 | Integrity rules | `project/hiresense/scoring/integrity.py` | 6 rules; 74 flagged on 100K (≈ 80 planted) |
| 20 | Engine (features, fusion, explanations, availability) | `project/hiresense/pipeline.py` | ~4 min build, ~6 s per JD on 100K |
| 21 | Fixes after review of outputs | parser headings, filler/logistics, evidence-based explanation tone, punctuation | |

### D. Benchmark & evaluation tooling
| # | What | File |
|---|---|---|
| 22 | Benchmark JDs: JD1 official (hackathon note removed), JD2 Senior Data Engineer, JD3 Python Backend, JD4 Data Scientist (Forecasting) | `project/benchmark/labeling/jds/` |
| 23 | Frozen relevance rubric (0–4, general rules, JD anchors) | `project/benchmark/labeling/rubrics/rubric.md` |
| 24 | Annotator card (excludes engagement signals by design) | `project/benchmark/labeling/cards.py` |
| 25 | Metrics (nDCG, MAP, P@k, MRR, judged@k) + unit tests (3 pass) | `project/benchmark/metrics.py`, `project/tests/test_metrics.py` |
| 26 | Baselines S0 random, S1 BM25, S2 dense full-JD, S3 PR-1, S4 old repo | `project/benchmark/baselines.py` → `benchmark/runs/` |
| 27 | v2 runner (runs + features for tuning) | `project/benchmark/run_v2.py` |
| 28 | Pool builder (top-30 per system + stratified random; incremental) | `project/benchmark/labeling/build_pools.py` → `benchmark/labeling/pools/` (543 candidates) |
| 29 | LLM annotator for OpenAI-compatible endpoints (Qwen) with verbatim-quote checking | `project/benchmark/labeling/annotate.py` |
| 30 | Batch prepare/collect for agent annotators | `project/benchmark/labeling/claude_batches.py` |
| 31 | Merge, human queue, weighted κ, final qrels | `project/benchmark/labeling/merge.py` |
| 32 | Human review web app (blind audit / adjudication modes) | `project/benchmark/labeling/review_app.py` |
| 33 | Tuning (dev JDs only), evaluation, ablations | `project/benchmark/experiments.py` |
| 34 | Real-résumé benchmark (8 JDs, titles removed) | `project/benchmark/kaggle_bench.py`, `project/benchmark/labeling/jds_kaggle/` |

### E. Runs and labelling
| # | What | Result |
|---|---|---|
| 35 | Baselines S0, S1, S4 | done |
| 36 | S2/S3 on 100K | done (S2 encode 2,560 s) |
| 37 | v2 (default weights) on 100K × 4 JDs | done; plausible top-3 per JD |
| 38 | Local Qwen3.6-35B annotator (pilot) | 62 saved records, first 60 used for the pilot; 24–29 s/item; κw 0.47 vs Claude; too lenient → **replaced** (see `human_tasks_and_timeline.md` §5) |
| 39 | **Annotator A: 16 Claude Opus agents** | 543 labels, 100 % verbatim quotes |
| 40 | **Annotator B: 16 Claude Sonnet agents** (replaced Qwen on user request) | 543 labels; κw vs A 0.83–0.94; 0 identical rationales (independence check) |
| 40a | Pool round 2: S2/S3 top-30 → +167 candidates; 12 more agents (6 A + 6 B, private scratch folders) | pool 710, all double-labelled; κw 0.82–0.92 |
| 40b | Human review queue | **186 items** (86 adjudicate + 100 blind audit) → `project/benchmark/labeling/review/queue.csv` |
| 40c | Provisional evaluation on A/B-min labels (all 6 systems) | v2 best on all 4 JDs; see final_plan §11c |
| 41 | Provisional evaluation on A-only labels | v2 0.87/0.87/0.73/0.77 vs BM25 0.49/0.33/0.63/0.39 nDCG@10; old repo 0.12 (keyword-stuffing trap) |
| 42 | Integrity cross-check | A-annotator fraud flag on CAND_0039754 matched v2's rule independently |
| 42b | Integrity corruption validation | 100 % recall at tested strong corruptions, with 5.2 % at the below-threshold low-assessment setting and 0 % at the other tested below-threshold settings; flag rate 0.074 % on unmodified pool |
| 42c | User decision: no human review → LLM adjudication (4 Opus agents) with written adjudication notes | `project/benchmark/labeling/rubrics/adjudication_notes.md`, `project/benchmark/labeling/adjudication_packets.py` |
| 43 | Kaggle (real-résumé) benchmark | v2 0.707 nDCG@10 vs BM25 0.641 / dense 0.630 (strict); MRR 0.883 vs 0.646; failure analysis of sysadmin JD → multi-family label variant (disclosed) |

### F. Documentation
| # | File |
|---|---|
| 44 | `docs/Phase 1 Final/final_plan.md` (moved here from "Till Phase 1 Mid") — master plan, checklist §11, runbook §11b, provisional findings §11c |
| 45 | `docs/Phase 1 Final/architecture.md` — learning & presentation guide |
| 46 | `docs/Phase 1 Final/human_tasks_and_timeline.md` — human effort, dates, Qwen timing |
| 47 | `docs/Phase 1 Final/work_log.md` — this file |

### G. Final labelling, tuning and experiments (evening, 26 Nov)
| # | What | Result |
|---|---|---|
| 48 | LLM adjudication: 4 Claude Opus agents, one per JD, with written adjudication notes | 186 round-two items (86 disagreements + 100 blind audit); final queue 191 after S6; audit κw 0.57–0.96 |
| 49 | Final qrels frozen | 744 labels (653 consensus, 91 adjudicated) |
| 50 | Weight tuning on dev JDs (JD2, JD3) | dev 0.817 → 0.933; untouched test 0.771 → 0.875 |
| 51 | Tuned engine run (S6) + labelling of its 34 unjudged top-30 (A + B + 5 adjudicated) | judged@10 = 1.0 for S1–S6 where available |
| 52 | Final evaluation, ablations, keyword-stuffing test, efficiency | `docs/Phase 1 Final/results.md` |

### H. Demo + roadmap (night, 26 Nov)
| # | What | Result |
|---|---|---|
| 53 | User decision: demo must be Python-API based, simple corporate UI, no login (instead of Streamlit; no Spring Boot) | Decision log updated |
| 54 | `project/app/api.py`: FastAPI service (health, pools, sample jobs, parse, rank, candidate detail); pools built in a background thread | 100K pool ready in ~17 s, 17.9K résumé pool in ~10 s; rank 2.3 s / 1.4 s |
| 55 | `project/app/static/`: recruiter page (plain HTML/CSS/JS, no external requests): JD input/upload, parsed-JD panel, shortlist table, candidate drawer, CSV export, phone layout | The résumé screenshot is in `docs/Phase 1 Final/screenshots/`. Older screenshots are in `project/dataset/archive/phase1-screenshots/`. |
| 56 | `pipeline._row` now also returns `fit`, `requirements_met/total`, `gaps` (display fields only; scores unchanged) | |
| 57 | `tests/test_api.py` (4 tests on a tiny pool) | `pytest`: 7 passed |
| 58 | Finding: `overlapping_jobs` fires on 17 % of real résumés | Logged; Phase-II M7 |
| 59 | `docs/Phase 1 Final/phase2_roadmap.md`: done vs remaining for Phase-II Mid/Final with acceptance criteria | |

## Next (machine side)
1. Report drafting support (chapters, figures, tables from results.md) — team writes the text in their own words.
2. Phase-II: follow `phase2_roadmap.md` (M1–M8, then F1–F7).
