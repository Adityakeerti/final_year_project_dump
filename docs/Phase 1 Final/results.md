# Phase-I Results (final, 26 Nov 2026)

> Every number in this file was produced by a script in `project/` (paths given) and can be reproduced with the
> runbook in `final_plan.md` §11b. Use these numbers in the report (Chapter 7: Prototype Implementation & Results).
> **Disclosure for the report:** all relevance labels were produced by LLM agents (Claude Opus 5.5 and Claude
> Sonnet 5.5 as two independent annotators, independent Claude Opus 5.5 agents as adjudicators). There was **no
> human verification** (team unavailable during exams). This must be stated as a limitation.

---

## 1. Benchmark (synthetic 100K pool, 4 JDs)

| | |
|---|---|
| Candidate pool | 100,000 synthetic profiles (original challenge bundle) |
| Job descriptions | JD1 Senior AI Engineer (official), JD2 Senior Data Engineer, JD3 Python Backend, JD4 Data Scientist (Forecasting) |
| Split | **dev = JD2, JD3** (weights tuned here) · **test = JD1, JD4** (never used for tuning) |
| Pooling | top-30 of every system + stratified random; 744 labelled candidate–JD pairs (JD1 184, JD2 200, JD3 191, JD4 169) |
| Labels | 0–4 rubric (`project/benchmark/labeling/rubrics/rubric.md`); final = adjudicator on 91 disagreements, lower A/B grade on 653 other items, including 115 unequal grades |
| Files | `project/benchmark/labeling/final/qrels.csv`, `project/benchmark/labeling/final/agreement.md` |

### 1.1 Label reliability
| JD | κw (A vs B) | Exact A=B | Blind audit: κw (adjudicator vs consensus) | Audit within 1 grade |
|---|---|---|---|---|
| JD1 | 0.920 | 73 % | 0.565 | 92 % |
| JD2 | 0.853 | 72 % | 0.959 | 100 % |
| JD3 | 0.816 | 84 % | 0.762 | 100 % |
| JD4 | 0.798 | 61 % | 0.952 | 100 % |
κw = quadratic-weighted Cohen's kappa. A pilot with a local Qwen3.6-35B model as annotator B reached only κw = 0.47
on JD1 and was replaced. JD1's lower audit agreement is a known weakness (hardest JD, most soft constraints).

---

## 2. Main results (Table 7.1 for the report)

nDCG@10 / P@10 (relevant = grade ≥ 3). Judged@10 is 1.0 for S1–S6 wherever a run exists. S0 has judged@10 = 0.0 on all four JDs.

| System | JD1 (test) | JD4 (test) | **Test mean** | JD2 (dev) | JD3 (dev) | Dev mean |
|---|---|---|---|---|---|---|
| S0 Random | 0.000 / 0.0 | 0.000 / 0.0 | 0.000 / 0.00 | 0.000 | 0.000 | 0.000 |
| S1 BM25 (whole JD) | 0.477 / 0.7 | 0.440 / 0.4 | 0.459 / 0.55 | 0.330 | 0.630 | 0.480 |
| S2 Dense MiniLM (whole JD) | 0.000 / 0.0 | 0.313 / 0.2 | 0.157 / 0.10 | 0.468 | 0.316 | 0.392 |
| S3 PR-1 pipeline | 0.459 / 0.8 | 0.394 / 0.3 | 0.427 / 0.55 | 0.548 | 0.526 | 0.537 |
| S4 Old hackathon repo | 0.122 / 0.1 | – | – | – | – | – |
| S5 v2 (default weights) | 0.749 / 0.9 | 0.793 / 0.8 | 0.771 / 0.85 | 0.872 | 0.761 | 0.817 |
| **S6 v2 (tuned on dev)** | **0.847 / 1.0** | **0.903 / 1.0** | **0.875 / 1.00** | 1.000 | 0.867 | 0.933 |

Source: `project/benchmark/results/synthetic_results.csv` (`python -m benchmark.experiments evaluate`).

**How to read it**
- On the unseen test JDs, tuned v2 roughly **doubles** nDCG@10 over BM25 (0.459 → 0.875) and PR-1 (0.427 → 0.875);
  every one of its top-10 picks is relevant (P@10 = 1.0).
- S2 = 0.000 on JD1 is PR-1's 256-token truncation bug, now measured: the model only "saw" the company
  introduction and ranked keyword-stuffed non-technical profiles first.
- The old hackathon repo (0.122) fell for the keyword-stuffing trap (e.g., a Graphic Designer with AI skills only
  in the skills list).
- JD2 = 1.000 is a **dev** JD (weights were tuned on it) — do not headline it.
- Tuning: coordinate search over 9 weights on JD2+JD3; dev 0.817 → 0.933, test 0.771 → 0.875
  (`project/hiresense/data_files/weights.json`). The largest tuned weight is constraint fit (0.2).

---

## 3. Ablations (Table 7.2) — tuned v2 with one component removed

| Removed component | Dev nDCG@10 | Test nDCG@10 | Comment |
|---|---|---|---|
| none (full) | 0.933 | 0.875 | |
| constraint fit (location / notice / work mode) | 0.410 | 0.487 | largest effect — the rubric encodes the JDs' stated constraints, so this reflects alignment with hiring policy rather than text understanding |
| integrity checks | 0.933 | 0.775 | matters on test JDs (impossible profiles otherwise rank high) |
| BM25 | 0.918 | 0.834 | exact tool names help |
| negative ("not a fit") clauses | 0.910 | 0.840 | small help |
| requirement coverage | 0.753 | 0.858 | core matcher; large effect on dev |
| experience fit | 0.848 | 0.875 | helps dev only |
| skill evidence | 0.914 | 0.881 | **no help on test** (slightly better without) — candidate for removal/redesign |
Source: `project/benchmark/results/ablations.md`. Some ablated rankings surface unlabelled candidates
(judged@10 0.75–0.95), which count as non-relevant, so drops are slightly overstated.

---

## 4. Real-résumé benchmark (Table 7.3) — Kaggle "Resume Dataset – Structured"

17,938 unique résumés (after removing 36,995 duplicates), 8 job families, **headline and all job titles removed** from
the text so systems must use skills/abilities evidence; relevance = job family from the headline (weak labels).

| System | nDCG@10 (strict labels) | nDCG@10 (multi-family labels) | P@10 | MRR (strict) |
|---|---|---|---|---|
| S1 BM25 | 0.641 | 0.655 | 0.675 | 0.646 |
| S2 Dense MiniLM | 0.630 | 0.630 | 0.625 | 0.729 |
| **S5 v2 (default weights)** | **0.707** | **0.724** | 0.675 | **0.883** |
Source: `project/benchmark/results/kaggle_bench.csv`.
- On real résumés the gain is **modest** (+0.07 nDCG@10, +0.24 MRR over BM25, equal P@10). The synthetic benchmark uses only 44 distinct work descriptions. In the real-résumé benchmark, ability text retained matching role terms in 4,300 of the 8,920 records with a strict job-family label.
- Failure case: v2 scored 0.0 on the sysadmin JD under strict labels; its top-10 were genuine sysadmins whose
  headlines said "Network Administrator + Systems Administrator" etc. Multi-family labels were added **after** this
  analysis (disclosed) and are reported alongside the strict ones.

---

## 5. Robustness to keyword stuffing (Table 7.4)

All JD skills appended (as "expert, 36 months") to up to 100 grade-0 profiles per JD; whole 100K pool re-ranked.

| JD | BM25 median rank (before → after) / count in top-100 | PR-1 | v2 (tuned) |
|---|---|---|---|
| JD1 | 14,045 → 848 / 4→4 | 39,849 → 12,314 / 3→3 | 36,996 → 8,519 / 2→2 |
| JD2 | 71,723 → 4,361 / 0→0 | 53,355 → 16,959 / 0→0 | 60,034 → 7,044 / 0→0 |
| JD3 | 52,918 → 575 / **0→7** | 51,538 → 26,470 / 0→0 | 52,934 → 8,306 / 0→0 |
| JD4 | 42,039 → 2,312 / 0→0 | 42,851 → 23,487 / 0→0 | 50,413 → 11,505 / 0→0 |
Source: `project/benchmark/results/stuffing_eval.md`.
- BM25 is the most vulnerable (7 stuffed profiles entered the top-100 for JD3).
- No stuffed profile newly entered v2’s top 100. Two JD1 profiles stayed in the top 100. The median rank improved by about 28K–53K places
  because its BM25 component also indexes the skills list and listed skills earn up to 0.3 skill evidence.
  Phase-II fix to test: index only work descriptions for BM25.
- PR-1 limits candidate text to 1,500 characters and reads at most 15 listed skills. Both limits can hide appended terms.

---

## 6. Integrity (fraud / honeypot) checks (Table 7.5)

- Flag rate on the unmodified 100K pool: **74 / 100,000 (0.074 %)**; the dataset README states ~80 planted honeypots.
  PR-1 flagged 46 and had a bug (it read assessment scores from a non-existent field).
- Synthetic corruption of 500 clean profiles per setting (`project/benchmark/results/integrity_eval.md`):

| Anomaly | Below threshold | At/above threshold |
|---|---|---|
| Claimed years inflated (threshold ≥ 3 y) | +2 y: 0 % | +3 / +4 / +6 y: 100 % |
| Job duration contradicts dates (> 6 months) | +4 mo: 0 % | +8 / +12 / +24 mo: 100 % |
| Expert skills with 0 months (≥ 3) | 2 skills: 0 % | 3 / 5 skills: 100 % |
| Expert skills with assessment < 35 (≥ 3) | 2 skills: 5.2 % | 3 / 5 skills: 100 % |
| Impossible dates (end before start) | – | 100 % |
- Caveat: rules were designed for these patterns, so 100 % at strong corruption is expected by construction; the
  test confirms correct implementation and shows exactly where each threshold stops catching subtle cases.

---

## 7. Efficiency (Table 6.x / 7.6)

| Step (100K pool, Intel i5-13450HX, 16 threads, CPU only) | Time |
|---|---|
| Load 100K candidates (pickle cache) | 2.1 s |
| Engine build, warm embedding cache (8,922 unique chunks) | 14.8 s |
| Engine build, cold (embed all chunks) | ~219 s (measured while other jobs shared the CPU) |
| Rank all 100K + explain top-100, per JD | **2.3–2.4 s** |
| Peak RAM | 3.4 GB |
Source: `project/benchmark/results/efficiency.md`. (PR-1's dense baseline needed 2,560 s just to embed 100K full texts.)

---

## 8. Limitations to state in the report
1. LLM-only labels (two Claude models + Claude adjudicator), no human verification; same model family → correlated errors possible; JD1 audit agreement only κw 0.57.
2. The challenge data is synthetic and templated (44 distinct job descriptions) → optimistic absolute scores; real-résumé gain is modest.
3. Weights tuned on only 2 dev JDs; 2 test JDs; small number of queries.
4. The constraint feature's large effect reflects the rubric's labelling policy.
5. v2 is not fully robust to keyword stuffing; skill-evidence feature did not help on test JDs.
6. Integrity thresholds were set by inspecting the data; validated only with synthetic corruption.
7. dataset2 uses weak (headline-family) labels; one label variant was added post-hoc (disclosed).
8. The `overlapping_jobs` integrity rule flags 3,056 of 17,938 real résumés (17 %) versus 0.074 % of the synthetic dataset
   pool: concurrent jobs are normal in real careers, so this rule does not transfer to real data (Phase-II fix).
