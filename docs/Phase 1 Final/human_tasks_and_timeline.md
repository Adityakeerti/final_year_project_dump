# Human Tasks, Effort & Timeline (Phase-I Final, 2026-11-26 → 2026-12-05)

> What only the team can do, how long it takes, and from when. Machine work (coding, LLM labelling,
> experiments) is listed in `work_log.md`. Update the "Done?" column as you go.

## 1. Summary

| | Estimate |
|---|---|
| Total human effort (whole team) | **≈ 64–72 person-hours** over 9 days (label review removed — see §3) |
| Of which label review | **0** — team is in exam period; replaced by an independent LLM adjudicator (26 Nov, user decision) |
| Of which literature review + report + PPT | **≈ 52–60 person-hours** (cannot be delegated: the guideline requires your own words and that every member can explain everything) |
| First human task starts | **Fri 27 Nov** (morning) |

## 2. Task list with dates

| # | When | Task | Who | Effort | Done? |
|---|---|---|---|---|---|
| H1 | 27 Nov (30 min) | Read `benchmark/labeling/jds/JD2–JD4` and `benchmark/labeling/rubrics/rubric.md` once; confirm they are sensible job descriptions (they were written by AI and are disclosed as team-authored queries — you must be able to defend them) | all 4 | 0.5 h each | ☐ |
| H2 | 27 Nov | Check the original challenge dataset's terms of use allow academic use; note the citation | 1 person | 0.5 h | ☐ |
| H3 | ~~27–28 Nov~~ | ~~Label review round 1~~ **CANCELLED — resolved by an independent LLM adjudicator (see §3)** | – | 0 | – |
| H4 | 28 Nov – 3 Dec | Literature review: 25–30 papers, 7–8 per member, each summarised **in your own words** + the comparison-table row (Author & Year, Title, Method, Dataset, Findings, Limitations). **Verify every paper exists** (Google Scholar / DOI) | all 4 | ≈ 6–8 h each | ☐ |
| H5 | ~~30 Nov~~ | ~~Label review round 2~~ **CANCELLED — LLM adjudicator** | – | 0 | – |
| H6 | 1–2 Dec | Study `docs/Phase 1 Final/architecture.md`; each member owns 2–3 modules and explains them to the others | all 4 | ≈ 2 h each | ☐ |
| H7 | 2 Dec | Capture updated screenshots and run the demo once yourself (`cd project && .venv/bin/uvicorn app.api:app --port 8000`, open http://127.0.0.1:8000) so the presenter can drive it live | 1 person | 0.5 h | ☐ |
| H8 | 3–4 Dec | Write report chapters **in your own words** (guideline §9 requires the students’ own words). Suggested split: Abstract+Intro (A), Lit review+Gap (B), Methodology+HW/SW (C), Prototype+Results+Limitations (D) | all 4 | ≈ 5 h each | ☐ |
| H9 | 4 Dec | Mentor review of the report; **Certificate page signed by Ms. Preeti Badhani** (reports without it are not evaluated) | team lead | 1 h | ☐ |
| H10 | 5 Dec | PPT + demo rehearsal; every member answers the viva questions in architecture.md §11 | all 4 | ≈ 2 h each | ☐ |
| H11 | throughout | Keep the laptop on during long runs; if this AI session ends, hand `final_plan.md` to the next AI | team lead | – | ☐ |

## 3. Label review — UPDATE 26 Nov: replaced by an LLM adjudicator
The team was in exams. The final queue contained 191 items, with 91 adjudications and 100 blind audits, assigned to **independent Claude Opus 5.5
adjudicator agents** (one per JD) using the frozen rubric plus written `benchmark/labeling/rubrics/adjudication_notes.md`
(fixed readings of notice-period tolerance and relocation, written before adjudication). Disagreement items show
both annotators' labels as hints; the 100 audit items are graded **blind** as a third independent label.
**Report requirement:** state that all labels are LLM-generated and LLM-adjudicated with no human verification, and
list it as a limitation. *Optional* (≈ 15 min, any one member, any time before the viva): spot-check 20 random labels
in the review app — it would let you report a small human-agreement number.

### (Original plan, kept for the record)

**Machine side (done by AI):** every pooled candidate is labelled independently by two annotators:
Annotator A = Claude Opus 5.5 agents, Annotator B = Claude Sonnet 5.5 agents (B replaced the local Qwen model,
see §5). Both use the same frozen rubric and never see system scores or each other's labels.

**Human side:** a candidate reaches a human only if
1. A and B differ by ≥ 2 grades, or one says relevant (≥ 3) and the other not, or
2. their integrity (fraud) flags disagree, or an evidence quote failed the verbatim check, **plus**
3. a **blind audit** of 25 random agreed items per JD (100 total) to measure how accurate agreed labels are.

**Size of the job (measured 26 Nov, round-two pool of 710 candidates, every one labelled by both annotators):**
| JD | Pool | Disagreements to adjudicate | Blind audit | Total |
|---|---|---|---|---|
| JD1 Senior AI Engineer | 175 | 11 | 25 | 36 |
| JD2 Senior Data Engineer | 189 | 33 | 25 | 58 |
| JD3 Python Backend | 180 | 7 | 25 | 32 |
| JD4 Data Scientist | 166 | 35 | 25 | 60 |
| **Total** | **710** | **86** | **100** | **186 → ≈ 47 per member** |

Agreement between the two annotators (weighted κ): JD1 0.92, JD2 0.88, JD3 0.91, JD4 0.82. Most disagreements come
from how strictly to apply soft constraints (JD4 "45 days notice preferred", relocation within India, JD2 grade
3-vs-2 on otherwise similar pipeline profiles).

| | |
|---|---|
| Time per item with the review app | 1.5–2.5 min |
| **Per-member time, round 1** | **≈ 1.5–2 h** |
| Round 2 (tuned-engine additions, ≈ 30 Nov) | ≈ 20–40 items total → ≈ 15 min each |

The exact number is printed by `python -m benchmark.labeling.merge queue` once both annotators finish.

## 4. When the machine side needs the team
- The review app needs `benchmark/labeling/review/queue.csv` → generated by the AI (or you) with
  `python -m benchmark.labeling.merge queue` as soon as both annotators finish (expected **evening of 26 Nov / morning of 27 Nov**).
- After round 1: `python -m benchmark.labeling.merge final` freezes `benchmark/labeling/final/qrels.csv`; then tuning/evaluation runs
  automatically (≈ 15 min of compute).

## 5. Qwen (local model) — measured timing and why it was replaced
Measured on this laptop (RTX 4050 6 GB, 24 GB RAM). The published pilot statistics use the first 60 of the 62 saved records:

| Metric | Value |
|---|---|
| Mean latency | 28.9 s per candidate (median 23.7 s, min 16.8 s, max 60.9 s) — CPU was shared with embedding jobs |
| Items still needed at the time | 483 (of 543) + ≈ 100–180 future pool additions |
| Projected time | **483 × 23.7–28.9 s ≈ 3.2–3.9 h** for the current pool; **≈ 4.3–5.8 h** including future additions; + 0.4 h to redo the 60 with a corrected prompt |
| Agreement with Claude (JD1, 60 items) | weighted κ = 0.47, exact agreement 20 %, **43 % would need a human** |
| Main failure | systematically ~1 grade too lenient at the bottom (treated rubric caps as targets: a Civil Engineer got 2 for an AI role) and missed an obvious integrity case (claims 16.2 y vs 8 y history → graded 4) |

Measured result after the switch: Claude Opus vs Claude Sonnet weighted κ = 0.83–0.94 (vs 0.47 for Qwen on JD1);
0 of 543 rationales identical between A and B (no copying), 55 identical quote sets (expected: only 44 distinct
job descriptions exist in the pool).

Decision (user, 26 Nov): replace Qwen with a second independent Claude model (Sonnet 5.5) as Annotator B. The 62
Qwen records are kept in `benchmark/labeling/labels/qwen_v0_prompt/` as a documented pilot. Limitation to state: two
Claude models are less independent than two different model families, so the blind LLM audit measures agreement only.
