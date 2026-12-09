# Hire Sense v2 — System Architecture (learning & presentation guide)

> Purpose of this document: explain **what** the system does, **how** every part works, and **why** each design
> choice was made, so every team member can present and defend it in the Phase-I viva.
> Code lives in `project/`.
> **Scope:** §1–§9 and §10.1 describe the system **as built for Phase-I** (engine, evaluation, demo service).
> Only §10.2 looks ahead, with one planned Phase-II diagram. The full future plan (Phase-II Mid M1–M8, Final F1–F7,
> with acceptance criteria) is in `phase2_roadmap.md`. When a Phase-II item is built, move its description into
> §4 / §10.1 here and tick it in the roadmap.
> Final numbers are in `results.md` (labels are LLM-only, no human verification).

---

## 1. The idea in one paragraph

A recruiter pastes a job description (JD). Hire Sense reads it, works out what the job really requires
(must-haves, nice-to-haves, "not a fit" clauses, experience range, location, notice period), and then scores every
candidate in the pool by **evidence**: does the candidate's *described work* actually match each requirement?
It combines meaning-based matching (sentence embeddings) with exact keyword matching (BM25), structured checks
(experience, location, notice) and **integrity checks** that catch impossible or fraudulent profiles. Every
shortlisted candidate gets a short **explanation quoted from their own profile**, so nothing is invented. Finally,
we **measure** how good the ranking is against a labelled benchmark instead of just claiming it.

---

## 2. Big picture

```mermaid
flowchart LR
    subgraph OFFLINE["OFFLINE — once per candidate pool (~4 min for 100K)"]
        A[Raw data<br/>synthetic candidate JSONL / Kaggle CSV / PDF later] --> B[Adapters<br/>→ common Candidate format]
        B --> C[Chunker<br/>summary + one chunk per job + skills]
        C --> D[Dense encoder<br/>MiniLM embeddings<br/>unique-text cache]
        B --> E[BM25 index<br/>sparse matrix]
        B --> F[Integrity checker<br/>6 fraud rules]
        B --> G[Skill-evidence index<br/>skills used in job descriptions]
    end
    subgraph ONLINE["ONLINE — per job description (~6 s for 100K)"]
        J[JD text] --> P[JD Parser<br/>→ JobSpec]
        P --> R[Requirement embeddings]
        R --> S[Requirement coverage<br/>best chunk per requirement]
        D --> S
        P --> T[BM25 query]
        E --> T
        P --> U[Structured fit<br/>experience · location · notice · skills]
        G --> U
        S --> V[Fusion<br/>weighted sum × integrity]
        T --> V
        U --> V
        F --> V
        V --> W[Ranked list + grounded explanations]
    end
```

**Why split offline/online?** The expensive part (embedding thousands of texts) is done once. When a recruiter
changes the JD, only the JD's 20–40 requirement sentences are embedded, so ranking 100,000 candidates takes seconds
on a laptop CPU.

---

## 3. Walk-through with a real example (JD1 — Senior AI Engineer, 100K pool)

**Step 1 — Parse the JD.** The parser found 7 *must-have*, 10 *duty*, 5 *nice-to-have* and 10 *not-a-fit*
sentences, experience 5–9 years, locations Pune/Noida/India, notice ≤ 30 days. Company "vibe" paragraphs were
discarded automatically.

**Step 2 — Match requirements to evidence.** For each requirement sentence, the engine finds the candidate's
*single best-matching chunk* (a job description or summary) using cosine similarity of embeddings.

**Step 3 — Compute features and fuse.** Rank #1 was `CAND_0046064` (Senior NLP Engineer, 8.9 years):

| Feature | Meaning | Value | Weight (default) | Contribution |
|---|---|---|---|---|
| cov_must | avg best-match to must-haves | 0.459 | 0.35 | 0.161 |
| cov_duty | avg best-match to duties | 0.366 | 0.10 | 0.037 |
| cov_nice | avg best-match to nice-to-haves | 0.419 | 0.05 | 0.021 |
| cov_recent | must-have match using only the most recent job | 0.377 | 0.10 | 0.038 |
| neg | similarity to "not a fit" clauses | 0.478 | −0.10 | −0.048 |
| bm25 | exact keyword match (scaled) | 0.890 | 0.10 | 0.089 |
| skill_ev | JD skills shown in described work | 0.438 | 0.10 | 0.044 |
| exp_fit | years inside 5–9 range | 1.000 | 0.10 | 0.100 |
| constraint | location / notice / work-mode fit | 0.900 | 0.10 | 0.090 |
| **sum** | | | | **0.531** |
| × integrity multiplier | no fraud flags | 1.0 | | **final 0.531** |

**Step 4 — Explain.** Generated text (every quote is copied from the candidate's own profile):
> *Good fit: Senior NLP Engineer, 8.9 yrs; meets 3/7 key requirements. Evidence (Lead AI Engineer at Verloop.io):
> "Designed the offline evaluation framework from scratch — NDCG, MRR, recall@K calibrated against online A/B
> engagement metrics." Gaps: Production experience with embeddings-based retrieval systems…*

Note the explanation is honest: it lists **gaps** too, and its tone ("Good fit") comes from how many requirements
are evidenced, not from the rank number.

---

## 4. Modules (what · how · why)

### 4.1 Data model & adapters — `hiresense/schema.py`, `hiresense/adapters/`
- **What:** one common `Candidate` structure (experiences, skills, education, optional platform signals) and one
  `JobSpec` structure. Each data source has an adapter that converts into it.
- **Why:** the engine never depends on a specific dataset format; adding PDF résumés in Phase II means writing one
  new adapter, not changing the engine. Missing fields mean "unknown", never "bad".
- **Data-quality work:** the Kaggle dataset had every résumé duplicated ≥3 times (54,933 rows → 17,938 unique).
  The adapter de-duplicates by job-history signature so evaluation splits cannot leak.

### 4.2 JD Parser — `hiresense/jd/parser.py`, `hiresense/jd/vocab.py`
- **How:** (1) header regexes for experience ("5–9 years", "4+ years"), location, work mode, notice period;
  (2) detects section headings ("Must have", "Nice to have", "Not a fit", "What you will do"…) and classifies each
  section by keywords; (3) splits sections into requirement sentences, dropping filler ("We are explicit about
  this") and logistics (handled as constraints); (4) extracts skills using a **data-derived vocabulary**
  (1,652 skills from the synthetic profiles + frequent Kaggle skills, with common English words filtered out using word-frequency
  statistics).
- **Why rule-based, not an LLM?** Deterministic, explainable, CPU-only, and testable. The previous versions
  hard-coded one JD; the parser reads common headings and requirement phrasing.

### 4.3 Chunker — `hiresense/text.py`
- Splits each candidate into **evidence chunks**: summary, one chunk per job ("title at company: description"),
  and a skills chunk.
- **Narrative-first principle:** requirement coverage uses only summary/job chunks — what the person *did*. The
  skills list is used separately and weighted low, because skill lists are easy to stuff with keywords.

### 4.4 Dense retrieval — `hiresense/retrieval/dense.py`
- Model: `sentence-transformers/all-MiniLM-L6-v2` (384-dim, fast on CPU). Cosine similarity between unit vectors.
- **Unique-text cache:** only distinct texts are embedded and cached on disk (the 100K synthetic pool has only 8,922
  distinct chunks). This is why a full 100K build takes ~4 minutes, not hours.
- **Fixes the PR-1 bug:** PR-1 embedded the *whole* 1,514-word JD, but MiniLM reads only 256 tokens, so it only
  "saw" the company introduction. v2 embeds **each requirement separately** (each well under 256 tokens).

### 4.5 Requirement coverage — `hiresense/pipeline.py::_coverage`
For requirement *r* and candidate *c* with chunks *k*:

  coverage(c, r) = max over k of cos( emb(r), emb(k) )                                         (1)

  cov_must(c) = mean over must-have requirements r of coverage(c, r)                             (2)

Taking the **max over chunks** means one strong job is enough evidence; taking the **mean over requirements**
rewards candidates who cover *many* requirements. Implemented as one matrix product plus a gather, so it is fast.

### 4.6 Lexical matching — `hiresense/retrieval/bm25.py`
- Okapi BM25 (k1 = 1.2, b = 0.75) implemented on a SciPy sparse matrix (100K docs in ~13 s to index).
- Query = only the JD's requirement sentences (not the company blurb).
- **Scaling fix:** PR-1 min-max scaled BM25 within each pool, so the top candidate always got 100% even if weak.
  v2 scales against a theoretical upper bound based on the query and the pool’s term frequencies.

### 4.7 Structured fit — `hiresense/scoring/structured.py`
- **skill_ev:** a JD skill used in a described job = 1.0; only listed = at most 0.3 × trust
  (trust averages proficiency and duration, then applies an adjustment for assessment scores where present).
- **exp_fit:** 1.0 inside the JD's range; −0.25 per year below; −0.10 per year above (floor 0.3). Uses the dated
  career length if the claimed years look inflated.
- **constraint:** location (city match 1.0 → same country 0.7–0.85 → abroad 0.15–0.5 depending on relocation),
  notice period vs. JD tolerance, work-mode compatibility. A constraint the JD does not mention returns 1.0
  (neutral) — **no hard-coding**.

### 4.8 Integrity (fraud / honeypot) checks — `hiresense/scoring/integrity.py`
| Rule | Flag when | Severity |
|---|---|---|
| YoE inflation | claimed years − documented years ≥ 3 (≥ 5 = severe) | 1–2 |
| Duration mismatch | a job's stated months differ from its own dates by > 6 (> 18 severe) | 1–2 |
| Zero-month experts | ≥ 3 expert/advanced skills with 0 months of use (≥ 5 severe) | 1–2 |
| Assessment contradiction | ≥ 3 expert/advanced skills scored < 35/100 | 1 |
| Impossible dates | end before start, or start in the future | 2 |
| Overlapping jobs | two finished jobs overlap > 6 months | 1 |

Multiplier = 1.0 (no flags), 0.6 (severity 1), 0.3 (severity 2), 0.1 (≥ 3). **Evidence:** on the 100K pool,
rules 1–4 flag **74** candidates with almost no overlap between rule types; the dataset README says it planted
**~80 honeypots**. PR-1 flagged 46 and had a bug (it read assessment scores from a field that does not exist).

### 4.9 Fusion — `hiresense/pipeline.py::rank`

  score(c) = ( Σ_i w_i · f_i(c) ) × integrity_multiplier(c)                                       (3)

Weights live in `hiresense/data_files/weights.json`, are **tuned on development JDs only** (JD2, JD3) and evaluated on unseen
test JDs (JD1, JD4). Ties are broken by candidate ID so results are reproducible.

### 4.10 Explanations — `hiresense/pipeline.py::_row`
Lists requirements met / missing, quotes the best evidence sentence from the candidate's own job description (with
"at Company"), and lists concerns (integrity flags, experience outside range, notice, location). Platform engagement
(last active, response rate) is shown **separately as "availability"**, never mixed into relevance.

---

## 5. How we measure quality (evaluation architecture)

```mermaid
flowchart TB
    S1[BM25 baseline] --> POOL
    S2[Dense full-JD baseline] --> POOL
    S3[PR-1 pipeline] --> POOL
    S4[Old hackathon repo] --> POOL
    S5[v2 engine] --> POOL
    RND[Random samples<br/>catch what all systems miss] --> POOL
    POOL[Pool per JD<br/>top-30 of every system + random<br/>shuffled, no scores shown] --> A1[Annotator A<br/>Claude Opus agents]
    POOL --> A2[Annotator B<br/>Claude Sonnet agents]
    A1 --> M{Agree?}
    A2 --> M
    M -- "disagree / unverified quote / integrity differs" --> H[Human review<br/>team of 4, review app]
    M -- "agree" --> AU[25 random per JD<br/>blind human audit]
    H --> Q[Final labels qrels.csv]
    AU --> Q
    M -- "agree (not audited)" --> Q
    Q --> E[Metrics: nDCG@10, nDCG@50, MAP, P@10, MRR]
```

- **Rubric (frozen before any system was run):** grades 0–4 per candidate–JD pair; work descriptions are the main
  evidence; skills alone can never earn ≥ 3; "not a fit" clauses cap at 1; impossible profiles get 0.
- **Pooling** is the standard TREC method: you cannot label 100,000 candidates, so you label the union of every
  system's top results plus random samples. Unjudged candidates count as non-relevant (reported as judged@10).
- **Evidence quotes are machine-checked:** every annotator must quote the card verbatim; failures go to humans.
- **Metric nDCG@10** (primary): rewards putting the most relevant candidates at the very top, with graded relevance:

  DCG@k = Σ_{i=1..k} (2^{grade_i} − 1) / log2(i + 1),   nDCG@k = DCG@k / ideal DCG@k                (4)

- **Second benchmark (real résumés):** Kaggle dataset, 17,938 unique résumés, 8 job families, labels = job family,
  with **titles removed** from the text so systems must find people from skills/abilities evidence.

---

## 6. Baselines we compare against

| ID | System | Why it is included |
|---|---|---|
| S0 | Random | sanity floor |
| S1 | BM25 on the whole JD | classic keyword ATS |
| S2 | MiniLM on the whole JD | shows the 256-token truncation failure |
| S3 | PR-1 pipeline (as submitted) | our own earlier milestone |
| S4 | Old hackathon repo submission | our earlier, hard-coded system |
| S5 | v2 | this work (+ ablations: remove one component at a time) |

**Final** (see `results.md`): tuned v2 test-JD nDCG@10 = 0.875 (P@10 = 1.0) vs BM25 0.459, PR-1 0.427, dense 0.157;
the old repo scored 0.12 on JD1 because its top-10 included keyword-stuffed profiles (e.g., a Graphic Designer
with AI skills only in the skills list). On **real résumés** (dataset2) the gain is smaller: v2 0.707 vs BM25 0.641
nDCG@10, MRR 0.883 vs 0.646 — present this as the realistic estimate.

---

## 7. Datasets

| Dataset | Size | Role | Caveat |
|---|---|---|---|
| Synthetic challenge pool | 100,000 synthetic profiles | main benchmark + demo | only 44 unique job descriptions (templated); planted traps |
| Kaggle "Resume Dataset – Structured" | 54,933 rows → 17,938 unique | real-résumé benchmark | duplicates removed; no job descriptions, only titles/skills/abilities |
| resume_dataset_2 | 815 | smoke test only | role written verbatim in the text → leakage |

---

## 8. Key design decisions (be ready to defend these)

| Decision | Alternative | Why we chose it |
|---|---|---|
| Embed each requirement separately | embed whole JD | model reads only 256 tokens; whole-JD embedding saw only the company intro |
| Max-over-chunks, mean-over-requirements | one vector per candidate | one strong job is enough evidence; rewards breadth of coverage; explainable per requirement |
| Hybrid dense + BM25 | dense only / BM25 only | dense catches paraphrase; BM25 catches exact tools (Qdrant, dbt) |
| Skills list weighted low | count matching skills | skill lists are trivially keyword-stuffed (the dataset contains such traps) |
| Rule-based integrity with evidence | ML anomaly detector | no fraud labels exist; rules are explainable and validated by corruption tests |
| No LLM in the ranking path | LLM re-ranking | CPU-only, deterministic, cheap, no hallucination; LLMs used only offline for labelling (disclosed) |
| Weights tuned on dev JDs, tested on others | hand-picked weights | avoids over-fitting and makes claims measurable |
| Availability shown separately | mix engagement into score | keeps "fit" and "reachability" distinct; avoids circular evaluation |

---

## 9. Limitations (state these honestly)
1. The challenge data is synthetic and templated (44 job descriptions), so absolute scores are optimistic; the Kaggle
   benchmark is the real-résumé check.
2. Labels are LLM-only (two Claude models as annotators + Claude adjudicator, same family → possibly correlated
   errors); no human verification (team in exams). A human spot-check is planned for Phase-II (roadmap M8).
3. The rubric's integrity wording is somewhat vague; annotators differed on borderline cases.
4. MiniLM is a small general model; domain models or a cross-encoder may help (Phase II).
5. Integrity thresholds were chosen by inspecting the data; their accuracy is measured with synthetic corruption.

---

## 10. Demo service (Phase-I) and Phase II architecture

### 10.1 What runs today — `project/app/`
- **`app/api.py`** (FastAPI). At start-up a background thread builds one `Engine` per candidate pool
  (synthetic 100K ≈ 17 s, Kaggle résumés 17.9K ≈ 10 s, warm embedding cache), so the page opens immediately and shows
  "Preparing candidate pools…" until they are ready. Ranking calls share one lock because the engines share an
  on-disk embedding cache.
- **`app/static/`** (plain HTML/CSS/JS, no framework, no external requests, no login): the recruiter page.

| Endpoint | Purpose |
|---|---|
| `GET /api/health`, `GET /api/pools` | service status, pool sizes, how many profiles are flagged |
| `GET /api/sample-jobs` | the benchmark JDs, for quick demos |
| `POST /api/parse` | the JobSpec: requirements by section, skills, experience range, location, work mode, notice |
| `POST /api/rank` | top-N with score, requirement fit (met/total), explanation, gaps, 9 feature values, integrity flags, availability |
| `GET /api/candidates/{pool}/{id}` | full profile + flag messages for the detail drawer |
| `GET /docs` | auto-generated interactive API documentation (useful in the viva) |

Why FastAPI + plain page: one language for the whole team, typed request validation (pydantic), free OpenAPI docs,
and the Phase-II portal is the same service with a database added, not a rewrite.

### 10.2 Phase II (planned — details and acceptance criteria in `phase2_roadmap.md`)

```mermaid
flowchart LR
    UI[Recruiter + apply pages<br/>plain HTML/CSS/JS, no login] --> API[FastAPI service]
    API --> DB[(SQLite / PostgreSQL<br/>jobs · applicants · scores · feedback)]
    API --> ENG[hiresense engine]
    PDF[PDF résumé upload] --> PARSE[pdfplumber + section parser] --> ENG
    ENG --> CE[Cross-encoder re-ranker<br/>top-200 only]
    ENG --> NLI[NLI constraint gate<br/>location / work mode]
    DB --> LTR[LambdaMART trained on labels<br/>+ recruiter feedback]
```

---

## 11. Likely viva questions (with short answers)
- **Why not just use ChatGPT to rank?** Cost and latency for 100K candidates, non-deterministic scores, and
  hallucination risk. We use LLMs only offline to help create labels, and we disclose it.
- **How do you know your ranking is good?** A labelled benchmark (pooled, two LLM annotators + LLM adjudication),
  standard IR metrics, baselines, ablations and a second real-résumé benchmark.
- **What stops keyword stuffing?** Coverage uses work descriptions, not skill lists; listed skills count ≤ 0.3;
  the old repo's failure on stuffed profiles is our evidence.
- **Why cosine similarity / why MiniLM?** Normalised embeddings make cosine a dot product (fast); MiniLM is small
  and CPU-friendly. The ablations measure ranking features.
- **What is nDCG?** Formula (4): relevance gain discounted by position, normalised by the best possible ordering.
- **How is fraud detected?** Six explainable rules (§4.8); on the pool they flag 74 profiles vs ~80 planted.
- **What if a JD has no "Must have" section?** The parser falls back to sentences with requirement cues.

## 12. Glossary
- **Embedding:** a vector representing the meaning of a text; similar meanings → nearby vectors.
- **Cosine similarity:** angle-based similarity of two vectors (1 = same direction).
- **BM25:** keyword ranking function using term frequency, rarity (IDF) and document length.
- **Pooling:** labelling only the union of top results from many systems (+ random) instead of everything.
- **qrels:** the file of relevance labels (query, document, grade).
- **Ablation:** removing one component to measure its contribution.
- **Honeypot:** a deliberately planted fake/impossible profile used to test a system.
