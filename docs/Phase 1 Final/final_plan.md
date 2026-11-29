# Hire Sense — Final Execution Plan (Phase-I Final → Phase-II)

> **Read this first if you are an AI agent taking over.** This file is the single source of truth for
> the project plan. It was written on **2026-11-26** after a full audit of the code and data. Update the
> **Status Checklist (§11)** as you complete work, and append decisions to the **Decision Log (§12)**.
> Do not silently change a frozen decision; log the reason.

---

## 0. Project identity

| Field | Value |
|---|---|
| Title | **Hire Sense: AI-Based Smart Hiring and Recruitment Portal** |
| Team ID | CSE27-340 (course CSE 340), B.Tech CSE (AI & ML), Graphic Era Hill University |
| Team | Adityakeerti (2318236), Megha Singh (2319107), Aakash Maurya (2318107), Arpan Singh (2318492) |
| Mentor | Ms. Preeti Badhani |
| Next evaluation | **Phase-I Final** — ~10 days from 2026-11-26 (target **2026-12-05**) |
| Guideline | `docs/Phase 1 Final/Guideline-for-Major-Project-Phase-I-Final-Report-2026-27.pdf` |

**One-line idea:** A recruiter portal whose ranking engine scores candidates against *any* job description
using hybrid retrieval (dense + lexical), requirement-level matching, structured fit, and integrity
(fraud/honeypot) checks — producing a ranked shortlist with grounded, non-hallucinated explanations —
and whose accuracy is **measured** against a labelled benchmark, not asserted.

---

## 1. Folder map

```
FinalYear Project/
├── docs/                    ← reports, guidelines, THIS PLAN
├── project/                 ← THE major-project repo (git). All new code goes here.
│   ├── src/                 ← PR-1 code (kept untouched; used as the "PR-1 baseline")
│   ├── main.py              ← PR-1 CLI (kept)
│   ├── hiresense/           ← NEW v2 engine (written from scratch, see §5)
│   ├── labeling/            ← NEW benchmark JDs, rubrics, annotation pipeline (see §6)
│   ├── eval/                ← NEW metrics, experiment runner, robustness tests (see §7)
│   ├── app/                 ← NEW FastAPI service + simple recruiter web page (no login); extended in Phase-II
│   └── dataset/             ← raw data (gitignored); extracted/ holds unzipped CSVs
├── resumeRankerAi/          ← OLD hackathon repo (Gemini-Flash-written). REFERENCE ONLY. Do not import from it.
└── (local LLMs) /home/aditya/AI/models, server binary ~/llama-fork/build/bin/llama-server
```

---

## 2. Audit findings that drive this plan (verified 2026-11-26)

### 2.1 PR-1 pipeline (`project/src`) — ranking is broken
| Finding | Evidence | Root cause |
|---|---|---|
| Wrong top-10 for the Senior AI Engineer JD | Top-10 = Recsys Eng, then Backend, Frontend, Data, Cloud, Java, .NET…; #13 Mechanical Eng, #14 HR Manager | below |
| Semantic score barely varies | range 0.507–0.644, sd **0.034** over 50 candidates | JD is **1,514 words**; MiniLM truncates at **256 tokens** → only company intro embedded |
| Lexical score is relative | top of any pool always = 100% | BM25 min-max normalised per pool; query = whole JD incl. boilerplate |
| Hardcoding | YoE target 5–9 fixed in `main.py` | — |
| Fraud check bug | "assessment contradiction" never fires | reads `skill.assessment_score`; real field is `redrob_signals.skill_assessment_scores` |
| Fraud check weak | 0/50 flagged in sample; **46/100,000** flagged vs **~80 honeypots** stated in Redrob README | thresholds hand-set, few checks |
| Unsupported report claim | PR-1 report says fraud profiles "were penalized" | CSV shows **all 50 have penalty 1.0** → must be corrected in Phase-I report |
| sentence-transformers & rank_bm25 not installed in `.venv` | PR-1 actually ran on its fallbacks | — |

### 2.2 Old repo (`resumeRankerAi/`) — good ideas, hardcoded implementation
- **Good ideas worth re-implementing:** narrative-first candidate text; trust-weighted skills
  (proficiency × duration × endorsements × assessment); two-stage retrieve→rerank; behavioural signals;
  multiplicative integrity penalties; fact-grounded reasoning; offline precompute for 100K.
- **Flaws (why we do NOT port it):** `config.py` hardcodes the Redrob JD (AI skill tiers, consulting-firm
  list, Pune/Noida, YoE 6–8) and is imported by scorer/disqualifier/text modules → works for one JD only;
  `build_jd_text()` keeps the first 1,500 chars; `rank.py` falls back to a hand-written JD summary;
  all weights hand-picked and never evaluated; no benchmark, no baselines, no ablations.
- **Decision:** write v2 from scratch in `project/hiresense/`, using the old repo only as a reference for
  ideas. Every component must be justified by the evaluation in §7, not by authorship.

### 2.3 Datasets
| Dataset | Location | Size | Notes / caveats |
|---|---|---|---|
| **Redrob 100K** | `project/dataset/[PUB] India_runs_data_and_ai_challenge/.../candidates.jsonl` | 100,000 synthetic profiles, 47 titles, 23 behavioural signals, ~700 AI/ML-titled. **Only 44 unique job descriptions** and a 1,538-word vocabulary: 9 non-tech templates (~25K uses each), 6 software (~10K), 6 data (~1.8K), 6 mid-ML (~360), 6 strong-ML (~60), ~13 elite ranking/retrieval (≤12). Titles are shuffled randomly *within* a tier group, and skills lists are largely random noise (e.g., HR Manager with Kubernetes) | Planted traps: keyword stuffers, plain-language strong candidates, behavioural twins, ~80 honeypots. **No public labels.** Cite the Redrob hackathon bundle; verify terms of use. Title counts: 12 non-tech roles ~5.7K each; Software/FullStack/Cloud/Java/.NET/DevOps/Mobile/Frontend/QA ~2.7–3.4K each; Data/Analytics/Backend Eng ~700 each; ML/AI roles 6–167 each. |
| **dataset2** (Kaggle "Resume Dataset – Structured", suriyaganesh) | `project/dataset/extracted/dataset2/*.csv` | 54,933 person rows → **17,934 unique** | **Every resume is duplicated ×3** (some ×6–15). Must dedupe by experience signature BEFORE any split. Skills rows duplicated per person too. `01_people.name` is actually the headline/title. No job descriptions—only titles, firms, dates, skills, "abilities" fragments. |
| **dataset3** | `project/dataset/extracted/dataset3/resume_dataset_2.csv` | 815 rows, 5 roles | Templated synthetic; role appears verbatim in resume text → **leakage**. Smoke test only; never report metrics on it. |

---

## 3. Frozen decisions

1. **Rewrite, don't port.** v2 is new code in `project/hiresense/`. PR-1 `src/` stays as a baseline.
2. **Nothing JD-specific in code.** Everything about the job comes from the JD parser output (`JobSpec`).
   Generic knowledge (skill vocabulary, aliases) is data-derived and lives in data files, not code.
3. **Measure before claiming.** Baselines are run and labelled **before** v2 is tuned.
4. **Relevance definition** (what labels mean): *"How strongly would a recruiter want to shortlist this
   candidate for this JD"*, judged on skills/experience evidence and the JD's explicit constraints
   (experience range, location/relocation, work mode, notice period if stated). Platform engagement
   (login recency, response rate) is **not** part of relevance; it is shown as a separate
   "availability" indicator. Impossible/fraudulent profiles get grade 0.
5. **Grades 0–4.** 0 = not relevant / impossible profile; 1 = adjacent, wrong role; 2 = partial fit
   (some core requirements); 3 = good fit (most must-haves, no blocker); 4 = excellent (all must-haves +
   several nice-to-haves, no blocker). "Relevant" for P@k = grade ≥ 3.
6. **Dev/test split by JD.** Weights are tuned on dev JDs only; headline numbers are reported on test JDs.
7. **No LLM in the ranking path** for Phase-I (CPU-only, deterministic, explainable). LLMs are used only
   offline for annotation (disclosed) and, in Phase-II, optionally for agents.
8. **Disclose AI assistance** (coding + annotation) in the report; reuse of the team's own hackathon
   work is acknowledged.

---

## 4. Phase map

| Phase | What is shown |
|---|---|
| **Phase-I Final (now, ~10 days)** | v2 engine (any JD), labelled benchmark, baselines + ablations + robustness results, FastAPI demo + web page (no login), report |
| **Phase-II Mid** | Persistence (SQLite/PostgreSQL) behind the same FastAPI service; job + apply pages in the same plain corporate style, no login; PDF résumé intake with parsing-accuracy test; cross-encoder reranker + NLI constraint gate (each with ablation) |
| **Phase-II Final** | Learned ranking (LambdaMART, leave-one-JD-out) + fine-tuned bi-encoder on dataset2; recruiter feedback loop → new labels; fairness audit (e.g., education tier); interview-question agent; research paper |

The cross-encoder/NLI are intentionally deferred to Phase-II Mid so that phase has a measured gain to show.
**Item-by-item status, remaining work and acceptance criteria: `phase2_roadmap.md`.** Stack is Python only
(FastAPI + plain HTML/CSS/JS), no login, no Spring Boot/React (user decision, 26 Nov).

---

## 5. v2 engine architecture (`project/hiresense/`)

```
                     ┌──────────── OFFLINE (once per candidate pool) ───────────┐
 adapters/*  ──► Candidate (schema.py) ──► chunks (text.py) ──► dense index (embeddings, float16)
                                         └──► BM25 field index
                                         └──► integrity flags (integrity.py)
                     └──────────────────────────────────────────────────────────┘
 JD text ──► jd/parser.py ──► JobSpec {requirements[must/nice], skills, yoe_range, locations,
                                        work_mode, notice_max, negative constraints}
 ONLINE:
   Stage 1 recall : BM25(JobSpec terms) ∪ dense(requirements) → RRF → top-K (e.g., 2,000)
   Stage 2 score  : features for top-K
                    • requirement coverage  (per requirement: max sim over candidate chunks)
                    • lexical (BM25, corpus-level calibrated, not per-pool min-max)
                    • skill evidence (skill used in job descriptions > skill only listed; duration,
                      assessment, endorsements where available)
                    • experience fit (smooth curve from JobSpec.yoe_range; neutral if JD gives none)
                    • constraint fit (location/relocation, work mode, notice — only if JD states them)
                    × integrity multiplier
                    → weighted fusion (weights learned on dev JDs; config file, not code)
   Explain        : grounded explanation (matched requirements + evidence snippet, missing
                    must-haves, concerns). Every skill/company named must exist in the profile
                    (automatically tested).
```

| Module | Responsibility | Notes |
|---|---|---|
| `schema.py` | `Candidate`, `Job`(experience entry), `Skill`, `JobSpec` dataclasses | Optional fields for signals that only some sources have |
| `adapters/redrob.py`, `adapters/kaggle_structured.py` | Source → `Candidate` | dataset2 adapter dedupes persons and skills; PDF adapter in Phase-II |
| `jd/parser.py` | JD → `JobSpec` | Section detection (requirements / nice-to-have / about company); sentence split; regex for YoE ("5–9 years", "5+ years"), notice, work mode, locations; skill extraction by vocabulary match |
| `jd/vocab.py` + `data/skills_vocab.json` | Skill vocabulary + aliases | Built from skill names in Redrob + dataset2 (frequency-filtered) + small alias table |
| `text.py` | Candidate → chunks (summary, one per job: title+company+description, skills block) | Narrative-first; each chunk ≤ model max tokens |
| `retrieval/bm25.py` | BM25 (own implementation or rank_bm25) | Field weighting; corpus-level score calibration |
| `retrieval/dense.py` | Chunk embeddings + search | Models compared: all-MiniLM-L6-v2 (baseline), bge-small-en-v1.5, e5-small(-v2 / multilingual, cached locally); pick by dev NDCG |
| `scoring/requirements.py` | Requirement coverage + matched/missing lists | Must-have weight > nice-to-have |
| `scoring/structured.py` | Skill evidence, experience fit, constraint fit, (optional) availability | No JD-specific constants |
| `scoring/integrity.py` | Fraud/honeypot rules, each returning evidence | Rules: claimed YoE vs timeline; `duration_months` vs dates mismatch; end < start / future dates; overlapping full-time jobs; expert/advanced with 0 months; expert with low assessment (correct field); skill duration > career length; career start before plausible education end. Validated by corruption injection (§7.4) |
| `rank/fusion.py` | Stage-1 RRF, Stage-2 weighted fusion, deterministic tie-break | Weights from `configs/weights.json` |
| `explain.py` | Grounded explanation strings | Rank-consistent tone; varied, not templated |
| `pipeline.py` | `rank(job_text, pool) -> RankedList` | Used by eval and the FastAPI demo (`app/api.py`) |

---

## 6. Labelled benchmark & annotation pipeline (`project/labeling/`)

### 6.1 Benchmark JDs (Redrob pool)
| ID | JD | Split | Why |
|---|---|---|---|
| JD1 | Senior AI Engineer (official Redrob `job_description.docx`) | **test** | Richest, has traps |
| JD2 | Senior Data Engineer (written by us) | dev | ~2.1K data-titled candidates in pool |
| JD3 | Backend Engineer (Python) (written by us) | dev | Python-backend template + Java/full-stack adjacents → graded relevance |
| JD4 | Data Scientist — Forecasting (written by us) | **test** | Mid-ML templates (forecasting, predictive, NLP, CV) → graded relevance, different from JD1 |

Written JDs live in `labeling/jds/` and are disclosed as team-authored queries.

### 6.2 Pooling (standard TREC-style)
For each JD: union of top-30 from every system run (random-order), plus 50 stratified-random candidates
from title-related families plus 30 fully random. Expected ≈ 200–250 unique candidates/JD → **~900 total**.
When a new system (e.g., v2) is evaluated later, its unjudged top-30 are labelled incrementally with the
same protocol.

### 6.3 Annotators and who checks what
| Role | Who | Labels |
|---|---|---|
| Annotator A | **Claude** (while the subscription lasts — must finish by ~2026-11-29) via sub-agents; later additions: whichever strong model takes over | all pooled items |
| Annotator B ("verification buddy") | **Local Qwen3.6-35B-A3B** (IQ4_XS) via `llama-server` OpenAI-compatible API, thinking disabled, temp 0 | all pooled items |
| Adjudicator / gold | **Team (humans)** | (a) every item where A and B differ by ≥ 2 grades, or straddle the relevant line (one ≥3, other ≤2); (b) a random audit of 25 agreed items per JD |

Both annotators get the **same frozen rubric** (`labeling/rubrics/<JD>.md`), the JD, and a compressed
profile; they never see system scores or ranks. Output is JSON: `{grade, must_haves_met[], blockers[],
evidence_quotes[], integrity_concern}`. `evidence_quotes` are string-matched against the profile; a
failed match marks the label "unverified" and sends it to humans.

**Expected human workload:** disagreements ≈ 10–15% of ~900 ≈ 90–135, plus 100 audit items ⇒
**≈ 190–235 items total ≈ 50–60 per team member**, ~2–3 min each with the review sheet (≈ 2–2.5 h each).
Final label = human label where reviewed; otherwise the A/B consensus (they agree within 1 grade, so
take the **lower** of the two — conservative).

Report: weighted Cohen's κ (quadratic) for A–B, A–human, B–human on the audit set; label distribution per JD.

### 6.4 Local annotator setup (B)
```bash
~/llama-fork/build/bin/llama-server \
  -m ~/AI/models/Qwen3.6-35B-A3B-Uncensored/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf \
  --jinja -c 16384 -ngl 99 --n-cpu-moe 33 -fa on -ctk q4_0 -ctv q4_0 -b 512 -ub 128 -t 6 -np 1 \
  --host 127.0.0.1 --port 8080
```
Measured on this laptop (RTX 4050 6 GB, 24 GB RAM): ~24 s per candidate in practice (while the CPU
was also embedding) ⇒ ~900 items ≈ 6 h (run overnight). Commands:
`python -m labeling.build_pools` (re-run after new system runs; only adds) →
`python -m labeling.annotate --jd all --annotator qwen` (resumable). Keep the JD+rubric as a fixed prompt
prefix so llama-server's prompt cache reuses it. Disable thinking via
`"chat_template_kwargs": {"enable_thinking": false}`.

### 6.5 dataset2 benchmark (no manual labels)
Deduped ~17.9K persons. Map headline (`01_people.name`) to ~10 title families (Java dev, Python dev,
front-end/UI dev, network admin/engineer, DBA, security analyst, project/IT manager, systems admin,
full-stack, data/BI). Write one short JD per family. Relevance = same family (binary). **Remove the
headline and all job titles from the candidate text** to avoid label leakage (benchmark = "find the
right people from skill evidence"). Metrics: NDCG@10, P@10, MRR.

---

## 7. Evaluation (`project/eval/`)

### 7.1 Metrics
NDCG@10 (primary), NDCG@50, MAP, P@10 (grade ≥3), MRR. Unit-tested against hand-computed examples.

### 7.2 Systems compared
| System | Description |
|---|---|
| S0 Random | sanity floor |
| S1 BM25-fullJD | BM25, whole JD as query |
| S2 Dense-fullJD | MiniLM, whole JD (truncated) — the PR-1 failure mode |
| S3 PR-1 | `project/src` as-is |
| S4 OldRepo | `resumeRankerAi` stage-1 as-is, **JD1 only** (its config is JD1-specific) |
| S5 v2 | full engine |
| S5-ablations | v2 − requirement chunking; − BM25; − dense; − skill evidence; − integrity; − narrative-first |

### 7.3 Robustness tests
- **Keyword stuffing:** append all JobSpec skills to the skill list of 100 grade-0 candidates; report
  mean rank change per system (smaller = better).
- **Paraphrase robustness:** candidates whose relevant evidence is described in plain language
  (no exact skill tokens) — compare recall of BM25 vs v2.

### 7.4 Integrity validation
Take 500 clean profiles, inject one anomaly type each (YoE inflation, date contradiction, 0-month
experts, low-assessment experts, overlapping jobs…); report detection recall per type and false-positive
rate on 500 untouched profiles. Also report how many of the 100K are flagged (Redrob states ~80
honeypots) and hand-inspect a sample of the flagged ones.

### 7.5 Efficiency
Offline precompute time, online latency per JD over 100K, peak RAM (measured with a script, not
estimated).

---

## 8. Step-by-step execution (10 days: 2026-11-26 → 2026-12-05)

| Day | Steps | Done when |
|---|---|---|
| **D1 (11-26)** | Plan (this file). Scaffold `hiresense/`, `labeling/`, `eval/`. Schema + Redrob & dataset2 adapters. dataset2 dedupe. Write JD2–JD4 + rubrics. | Adapters load both datasets; dedupe count logged |
| **D2 (11-27)** | Metrics module + tests. Baselines S0–S4 runnable. Pooling script → pools for JD1–JD4. Annotation pipeline (`annotate.py`) tested on 5 items with local Qwen. Start Qwen run overnight. | `labeling/pools/*.csv` exist; Qwen labels streaming to JSONL |
| **D3 (11-28)** | (Annotation finished early on D1.) Merge → disagreement sheet. **Team starts human review.** JD parser + chunking. | `labeling/review/to_review.csv` ready |
| **D4 (11-29)** | v2: dense chunk index for 100K, requirement coverage, BM25 calibrated, structured + fixed integrity, fusion, explanations. | `python -m hiresense.cli --jd ...` produces ranked CSV with explanations |
| **D5 (11-30)** | Incremental labelling of v2's unjudged top-30 (Qwen + human). Finalise labels. Tune weights on dev JDs (JD2, JD3). | `labeling/final/qrels.csv` frozen |
| **D6 (12-01)** | Full eval on test JDs; ablations; robustness (stuffing, paraphrase); integrity validation; dataset2 benchmark; efficiency measurement. | `eval/results/*.csv` + figures |
| **D7 (12-02)** | ~~Streamlit~~ **FastAPI demo + plain web page (done 26 Nov)**: paste/upload any JD, choose pool, see ranked list, requirement coverage, flags, availability. Screenshots. | Demo runs from a clean venv |
| **D8 (12-03)** | Freeze results; failure analysis (look at v2's worst misses per JD); tables/figures for report. | Results section drafted |
| **D9 (12-04)** | Report per guideline (Abstract, Intro, Lit review 25–30 papers + comparison table, Gap/Problem/Objectives, Methodology, HW/SW, Prototype). Correct PR-1 claims. | Draft to mentor |
| **D10 (12-05)** | PPT, demo rehearsal (every member can explain every module), buffer. | Ready |

**Critical path:** labels (D2–D5) — start annotation as early as possible. If time slips, drop in this
order: paraphrase test → JD3 → integrity corruption breadth. Never drop: baselines, JD1/JD4 test labels, ablations.

---

## 9. Report mapping (guideline §4–5)

| Chapter | Content source |
|---|---|
| Abstract | problem, approach, measured headline numbers on test JDs, prototype status |
| 1 Introduction | update PR-1 intro; address PR-1 evaluator feedback |
| 2 Literature Review | 25–30 papers (BM25, SBERT, E5/BGE, ColBERT, cross-encoders/monoBERT, LambdaMART, LinkedIn talent search, JobBERT/skill extraction, ESCO, résumé fraud, fairness in hiring, LLM-as-annotator studies); comparison table with required columns. **Verify every citation exists.** |
| 3 Gap / Problem / Objectives | gap must follow from lit review; objectives measurable (e.g., "beat BM25 and PR-1 on NDCG@10 on held-out JDs") |
| 4 Methodology | §5 architecture diagram, datasets (§2.3 sizes, dedupe), annotation protocol (§6), metrics/baselines (§7) |
| 5 HW/SW | laptop spec (RTX 4050 6 GB, 24 GB RAM, 16 threads), Python 3.14, libs; note GPU used only for offline annotation |
| 6 Prototype | Demo screenshots (`docs/Phase 1 Final/screenshots/`), API endpoint table, sample JD → shortlist, results tables, testing (`tests/`), status |

---

## 10. Phase-II backlog (for the next AI / later)
> Superseded by **`phase2_roadmap.md`** (Phase-II Mid M1–M8, Phase-II Final F1–F7 with acceptance criteria). Kept for history.
1. FastAPI service wrapping `hiresense.pipeline`; PostgreSQL schema (jobs, applicants, applications, scores, flags, feedback).
2. ~~React + Tailwind~~ Plain HTML/CSS/JS recruiter + apply pages served by FastAPI, no login (user decision 26 Nov).
3. PDF intake: pdfplumber/pypdf → section segmentation → `Candidate`; evaluate field-extraction accuracy on ~30 real PDFs (team's own, with consent).
4. Cross-encoder rerank (ms-marco-MiniLM-L-6-v2, cached locally) on top-200; NLI gate (nli-deberta-v3-small, cached) for location/work-mode; ablate each.
5. LambdaMART over v2 features (LightGBM), leave-one-JD-out CV; bi-encoder fine-tune on deduped dataset2 (person-level split).
6. Recruiter feedback → qrels; fairness audit; interview-question agent (LLM, grounded in profile); research paper.

---

## 11. Status checklist (update as you go)
- [x] Audit of PR-1, old repo, datasets (2026-11-26)
- [x] Final plan written (2026-11-26)
- [x] Scaffold + schema + adapters (`hiresense/schema.py`, `hiresense/adapters/`) + dataset2 dedupe (54,933 → 17,938)
- [x] JD1–JD4 written (`labeling/jds/`) + rubric frozen (`labeling/rubrics/rubric.md`)
- [x] Metrics module + unit tests (`eval/metrics.py`, `tests/test_metrics.py`)
- [x] Baselines S0–S4 all done
- [x] Pools built (S1, S4, v2-default, random strata); re-run `build_pools` after S2/S3 to add their top-30
- [x] Annotator B — **switched from local Qwen to 16 Claude Sonnet 5.5 agents** (user decision 26 Nov); 543 labels (`labeling/labels/claude_b/`); κw vs A: JD1 0.90, JD2 0.91, JD3 0.94, JD4 0.83. Qwen pilot (60 labels, κw 0.47) archived in `labeling/labels/qwen_v0_prompt/`
- [x] Annotator A (Claude) — 543 labels (JD1 143, JD2 134, JD3 137, JD4 129), 100% quotes verified (`labeling/labels/claude/`). **S2/S3 top-30 additions still need a second small Claude/strong-LLM batch** (`claude_batches prepare` → annotate → `collect`)
- [x] S2/S3 top-30 added (pool now 710: JD1 175, JD2 189, JD3 180, JD4 166), all labelled by A and B
- [x] Human review queue generated: `labeling/review/queue.csv` = **186 items** (86 adjudicate + 100 blind audit)
- [x] ~~Human adjudication~~ → **LLM adjudication** (4 Claude Opus agents, `labeling/review/adjudicator_labels.csv`) → qrels frozen (`labeling/final/qrels.csv`)
- [x] v2 engine first version (`hiresense/pipeline.py`, JD parser, integrity, structured, dense cache) — ranks 100K in ~6 s/JD after a ~4 min one-time build
- [x] Weight tuning on dev JDs → `configs/weights.json` (dev 0.817→0.933, test 0.771→0.875); tuned run S6 + its 34 unjudged top-30 labelled (5 adjudicated)
- [x] dataset2 benchmark run (strict + multi-family labels) → `project/eval/results/kaggle_bench.csv`
- [x] Integrity corruption test → `project/eval/results/integrity_eval.md` (step at each threshold; 0.074% flag rate on pool)
- [x] Keyword-stuffing test → `eval/results/stuffing_eval.md`
- [x] Ablations → `eval/results/ablations.md`; efficiency → `eval/results/efficiency.md`
- [x] **Consolidated results → `docs/Phase 1 Final/results.md`**
- [x] Test-JD results, ablations, robustness, integrity validation, dataset2 benchmark, efficiency (see results.md)
- [x] Demo: FastAPI service `app/api.py` + web page `app/static/` (no login) + API tests + screenshots in `docs/Phase 1 Final/screenshots/`
- [x] Done/remaining summary for Phase-II → `phase2_roadmap.md`
- [ ] Phase-I report + PPT

## 11b. Runbook (exact commands, run from `project/` with `.venv/bin/python`)
```bash
# 0. local annotator server (Qwen) — see §6.4 for the full command
# 1. baselines (S0..S4) and v2 runs
python -m eval.baselines --systems S0,S1,S2,S3,S4
python -m eval.run_v2                      # writes eval/runs/S5_v2__JD*.csv + eval/features/*.npz
# 2. pools (incremental) and annotation
python -m labeling.build_pools
python -m labeling.annotate --jd all --annotator qwen          # Annotator B, resumable
python -m labeling.claude_batches prepare --size 40            # Annotator A batches (any strong LLM)
#    -> annotate each labeling/claude_batches/JD*_bNN.md into claude_batches/out/JD*_bNN.jsonl
python -m labeling.claude_batches collect
# 3. human review
python -m labeling.merge queue
streamlit run labeling/review_app.py       # each member picks their name; ~50 items each
python -m labeling.merge final             # -> labeling/final/qrels.csv + agreement.md
# 4. experiments
python -m eval.experiments evaluate
python -m eval.experiments tune            # dev JD2+JD3 -> configs/weights.json
python -m eval.run_v2 --weights tuned --name S6_v2_tuned
python -m labeling.build_pools && (annotate the new items) && python -m labeling.merge final
python -m eval.experiments evaluate && python -m eval.experiments ablate
python -m eval.kaggle_bench
python -m pytest -q tests
# 5. demo (open http://127.0.0.1:8000, API docs at /docs)
uvicorn app.api:app --port 8000
```

## 11c. (Superseded by `results.md` — final numbers there) Provisional findings (A/B-min labels on the full 710-candidate pool; NOT final until human adjudication)
nDCG@10 (P@10 in brackets):
| System | JD1 | JD2 | JD3 | JD4 |
|---|---|---|---|---|
| S0 Random | 0.000 | 0.000 | 0.000 | 0.000 |
| S1 BM25 full JD | 0.454 (0.6) | 0.330 (0.4) | 0.630 (0.4) | 0.392 (0.3) |
| S2 Dense full JD (PR-1 dense part) | **0.000** (0.0) | 0.413 (0.2) | 0.316 (0.0) | 0.284 (0.1) |
| S3 PR-1 pipeline | 0.459 (0.8) | 0.548 (0.7) | 0.526 (0.3) | 0.394 (0.3) |
| S4 Old repo | 0.122 (0.1) | – | – | – |
| **S5 v2 (default, untuned)** | **0.749 (0.9)** | **0.872 (0.9)** | **0.725 (0.5)** | **0.766 (0.7)** |
- S2 = 0.000 on JD1 is the 256-token truncation bug made measurable: its top-30 for JD1 was 30/32 grade-0
  non-technical profiles with AI keywords only in skills lists.
**Real-résumé benchmark (dataset2, 17,938 unique résumés, 8 job families, titles removed; mean over 8 JDs):**
| System | nDCG@10 strict | nDCG@10 multi-family | P@10 | MRR (strict / multi) |
|---|---|---|---|---|
| S1 BM25 full JD | 0.641 | 0.655 | 0.675 / 0.688 | 0.646 / 0.646 |
| S2 Dense full JD | 0.630 | 0.630 | 0.625 | 0.729 / 0.729 |
| **S5 v2 (default)** | **0.707** | **0.724** | 0.675 / 0.688 | **0.883 / 0.938** |
- On real résumés v2's advantage is **modest** (≈ +0.07 nDCG@10, +0.24 MRR over BM25; equal P@10) — much smaller
  than on the templated Redrob data. Report this honestly; it is the realistic estimate.
- Failure case: v2 scored 0.0 on the sysadmin JD under strict labels. Its top-10 were genuine sysadmin profiles
  (VMware, Hyper-V, Windows Server, AD, Group Policy) whose headlines said "Network Administrator + Systems
  Administrator", "IT Systems Support Administrator" or a person's name → weak-label noise. A multi-family label
  variant (a headline naming two roles counts for both) was added **after** this analysis and is reported alongside
  the strict labels, applied identically to all systems.
- MAP@100 is ~0.04–0.05 for every system because each family has 400–1,600 relevant résumés (only 100 ranks scored).
- The old repo's JD1 top-10 contains a Graphic Designer and frontend engineers whose AI skills exist only in the skills
  list — it fell for the dataset's keyword-stuffing trap. v2's narrative-first matching avoids this.
- Caveats: single annotator; v2 contributed to the pool (judged@10 = 1.0 for v2 and BM25); weights untuned.
- Annotator notes to put in the report's limitations: (a) Claude batches may differ in how they applied the JD1 notice
  rule (30-day buyout treated as the tolerance → many −1 grades); (b) the rubric's integrity wording ("very low
  assessment scores") is vague — some batches flagged borderline cases (2 low assessments) that v2 deliberately does
  not; both kinds of disagreement are routed to humans by `labeling/merge.py`.
- Cross-check: when a Claude annotator flagged YoE inflation (CAND_0039754: claims 16.2 y, history 8.2 y), v2's
  integrity module flagged the same candidate independently.

## 12. Decision log
| Date | Decision | Reason |
|---|---|---|
| 2026-11-26 | Rewrite v2 from scratch; old repo reference-only | Old code hardwires one JD via `config.py`; no evaluation existed |
| 2026-11-26 | Relevance excludes platform engagement | Keeps labels about fit; avoids circularity with behavioural features |
| 2026-11-26 | Claude = Annotator A, local Qwen = Annotator B, humans adjudicate | Two independent model families + human gold on disagreements and audit |
| 2026-11-26 | dataset3 excluded from reported metrics | Role leaked verbatim into resume text |
| 2026-11-26 | JD3 DevOps → Python Backend; JD4 HR Manager → Data Scientist (Forecasting) | Redrob has no HR-work descriptions (non-tech titles are randomly paired with 9 non-tech templates) and only one DevOps template → those JDs could not be labelled meaningfully |
| 2026-11-26 | dataset2 benchmark is now **high priority** (not droppable) | Redrob is templated synthetic data; dataset2 is the only real-résumé evidence of generalisation |
| 2026-11-26 | Hackathon "final note for participants" removed from JD1 text | Meta-instructions, not job requirements |
| 2026-11-26 | Integrity rules 1–4 (YoE inflation ≥3y, duration vs dates >6 mo, ≥3 zero-month experts, ≥3 low-assessment experts) | On Redrob they flag 74 candidates with ~no overlap between types (README: ~80 honeypots); rules like "YoE > years since graduation" were rejected because they fire on 10% of the pool (generator noise) |
| 2026-11-26 | Annotator B = Claude Sonnet 5.5 agents instead of local Qwen | Qwen ≈ 24–29 s/item (≈ 4–6 h remaining), κw 0.47 vs A, treated rubric caps as targets, missed an integrity case. Limitation: A and B are the same model family → errors may correlate; the 100-item blind human audit is the main quality check |
| 2026-11-26 | Annotator-agent scratch scripts shared one folder; one B agent accidentally re-ran another's script (rewrote JD2_b02 B output with identical content) | Verified: 40 lines, ids in order, distribution as reported, 0 rationales identical to A. Future: give each annotator agent a private scratch folder |
| 2026-11-26 | **No human label review** (team in exams). Disagreements + audit resolved by independent Claude Opus adjudicators with written adjudication notes; final = adjudicator (disagreements) / min(A,B) (agreed); audit items graded blind = third label for reliability | User decision. Must be disclosed as LLM-only labelling; optional 20-item human spot-check recommended if time allows |
| 2026-11-26 | Did not request the user's Gemini/GPT API keys | Org policy: do not encourage sharing API keys; not needed |
| 2026-11-26 | dataset2: add multi-family labels as a sensitivity analysis | Failure analysis showed sysadmin 0.0 was label noise; disclosed as post-hoc, both label sets reported |
| 2026-11-26 | Pooling also includes v2 (default weights) top-30 | More diverse pool; v2-tuned additions will be labelled incrementally |
| 2026-11-26 | Annotator prompt: quotes must be contiguous spans, no ellipses (output-format only; rubric unchanged) | Qwen spliced quotes with "...", failing verbatim checks |
| 2026-11-26 | Demo = FastAPI + plain HTML/CSS/JS page, no login; replaces the planned Streamlit app; no Spring Boot/React in Phase II either | User decision: Python-API based, simple corporate UI. One stack the whole team can explain; Phase II extends the same API |
| 2026-11-26 | Résumé pool in the demo uses default weights and hidden job titles | Same setting as the measured real-résumé benchmark (results.md §4); tuned weights were fitted on Redrob only |
| 2026-11-26 | Finding: `overlapping_jobs` rule flags 3,056 / 17,938 (17 %) real résumés | Concurrent jobs are common in real careers (and Kaggle merges records); rule kept unchanged for Phase-I so measured results stay valid; Phase-II M7 makes it informational for real résumés |
