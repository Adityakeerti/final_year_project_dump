# Relevance Rubric (frozen 2026-11-26, before any system output was inspected)

You are judging how strongly a recruiter would want to **shortlist this candidate for this job**.
Use only the candidate card. Do not guess facts that are not on the card.

## Grades
| Grade | Meaning |
|---|---|
| 4 | Excellent: clear evidence for **all** must-haves, several nice-to-haves, no blocker, experience in or near the range |
| 3 | Good: evidence for **most** must-haves, no blocker; may have one gap (one must-have unclear, experience slightly outside range, location needs relocation) |
| 2 | Partial: relevant adjacent work that covers **some** core requirements, or a good profile with two or more gaps |
| 1 | Weak: related field but wrong role, or a JD "not a fit" clause applies |
| 0 | Not relevant: unrelated role, **or** the profile looks impossible/fraudulent (see integrity) |

## General rules (apply to every JD)
1. **Work descriptions are the main evidence.** What the person says they built/did in each role matters most.
2. **The skills list is weak evidence.** Skills listed with no supporting work description count for very little
   (lists can be keyword-stuffed). Never give grade ≥ 3 on skills alone.
3. **Titles are secondary.** If a job title and its description disagree, trust the description, but a current
   title from a clearly different field (e.g., non-technical title for a technical JD) caps the grade at 2.
4. **Experience range:** more than 2 years outside the JD range → at most grade 2, unless the JD explicitly says the
   range is flexible (then at most one grade lower than otherwise).
5. **Constraints stated in the JD** (location/relocation, work mode, notice period) count. Outside India and not willing
   to relocate, when the JD is India-based → at most grade 2. Notice period beyond the JD's stated tolerance → one
   grade lower.
6. **"Not a fit" clauses** in the JD are blockers → at most grade 1.
7. **Integrity:** if the card is internally impossible (claimed years far exceed the dated career history, dates
   contradict, many "expert" skills with 0 months of use, expert claims with very low assessment scores), set
   `integrity_concern: true` and grade 0.
8. **Do not use platform engagement** (it is not on the card by design). Judge fit only.

## JD-specific anchors

### JD1 — Senior AI Engineer (Redrob)
- Must-haves: production embeddings-based retrieval; production vector DB / hybrid search; strong Python; designing
  ranking evaluation (NDCG/MRR/MAP, A/B).
- Blockers: pure research with no production; entire career only at consulting/IT-services firms (TCS, Infosys,
  Wipro, Accenture, Cognizant, Capgemini, etc.); primary CV/speech/robotics without NLP/IR; AI experience only recent
  LangChain/OpenAI API calls without earlier ML production work; hasn't coded in 18+ months.
- 4 = owned/shipped an end-to-end ranking, search or recommendation system for real users at a product company,
  ~5–9 years (flexible), India-based or willing to relocate.
- 3 = strong production retrieval/ranking/recsys evidence with one gap.
- 2 = production ML adjacent to ranking (NLP pipelines, recommendation-style features, predictive models) without
  owning retrieval/ranking.
- 1 = data engineering / software engineering with only light ML exposure.
- 0 = non-technical or unrelated.

### JD2 — Senior Data Engineer
- Must-haves: production data pipelines; strong SQL + Python; orchestration (Airflow or similar); Spark or similar;
  cloud warehouse + transformation layer (Snowflake/BigQuery/Redshift, dbt).
- Blockers: dashboard/reporting-only analysts; software engineers with no data-platform work.
- 4 = builds and operates batch (and ideally streaming) pipelines with orchestration, Spark and a warehouse, 4–8 years.
- 3 = pipeline-building role covering most must-haves.
- 2 = backend+data hybrid, analytics engineering or data-science roles with some pipeline work.
- 1 = backend/software engineering without data-platform work, or ML roles with no pipeline ownership.
- 0 = non-technical or unrelated.

### JD3 — Backend Engineer (Python)
- Must-haves: professional backend development mostly in Python; production Python web framework
  (FastAPI/Django/Flask); strong relational DB; REST API design; containerised deployment.
- Blockers: frontend-only, mobile-only, QA/test-automation-only.
- 4 = Python backend services with a web framework + PostgreSQL + APIs in production, 3–7 years.
- 3 = Python backend covering most must-haves, or backend+data hybrid with substantial Python API work.
- 2 = strong backend in Java/.NET/Node without Python, or full-stack with substantial backend work.
- 1 = DevOps/cloud-only, data roles without API work, or other non-backend engineering.
- 0 = non-technical or unrelated.

### JD4 — Data Scientist (Forecasting & Predictive Modelling)
- Must-haves: predictive models used in production or real business decisions; Python scientific stack + gradient
  boosting; time-series forecasting; statistics/A-B testing; SQL.
- Blockers: pure research with no production/business impact; CV/speech specialist without tabular or time-series
  modelling; BI/reporting-only analysts.
- 4 = shipped forecasting and other predictive models in production, 3–6 years.
- 3 = production predictive modelling with one gap (e.g., no explicit forecasting, or forecasting without production).
- 2 = ML in production in another area (NLP, recommendation features), or mixed data-science/analytics roles.
- 1 = data engineering or software roles with light ML exposure.
- 0 = non-technical or unrelated.

## Output (JSON only)
```json
{"candidate_id": "...", "grade": 0, "must_haves_met": ["..."], "blockers": ["..."],
 "evidence_quotes": ["short verbatim quote from the card", "..."], "integrity_concern": false,
 "rationale": "<= 40 words"}
```
`evidence_quotes` must be copied **verbatim** from the card (they are machine-checked). Give 1–3 quotes.
