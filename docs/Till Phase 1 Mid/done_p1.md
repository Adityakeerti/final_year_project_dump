# Progress Report 1 (PR-1) — Technical Milestone Document
## Project: AI-Based Smart Hiring and Recruitment Portal
**Major Project 2026–27 | Department of Computer Science & Engineering**  
**Document Code:** `PR1-TECH-SUMMARY-V1`

---

## 1. Executive Summary

This document outlines the detailed technical progress achieved for **Milestone 1 (PR-1)** of the Major Project: **AI-Based Smart Hiring and Recruitment Portal**. 

The goal of this project is to build an end-to-end, B2B SaaS-ready recruitment platform that automates candidate discovery and screening. Unlike legacy Applicant Tracking Systems (ATS) that rely on superficial keyword matching, our platform implements a **Hybrid Semantic-Lexical Evaluation Engine** augmented with **Anti-Fraud & Anomaly Detection (Honeypot Screening)**.

---

## 2. What We Have Done Till Now (Detailed Technical Implementation)

We have engineered and validated the foundational core of the system inside the `project/` directory. The codebase is organized modularly, with human-readable code that executes in under **10 seconds on CPU**:

```
project/
├── dataset/                     # Benchmark datasets (sample + 100K JSONL)
├── src/
│   ├── loader.py                # Text ingestion, .docx XML parser, candidate builder
│   ├── fraud_detector.py        # 4-point authenticity & honeypot screening
│   ├── matcher.py               # Dense bi-encoder + BM25 lexical matcher
│   └── ranker.py                # Multi-factor score fusion & reasoning compiler
├── main.py                      # Unified CLI entrypoint with terminal table & CSV export
├── requirements.txt             # CPU-compatible dependencies
└── ranked_candidates.csv        # Evaluated and audited candidate shortlist output
```

### 2.1 Standardized Data Ingestion & Schema (`src/loader.py`)
* **Dual Format Ingestion:** Engineered support for both `.json` (benchmarking arrays) and `.jsonl` (large-scale 100K candidate streams).
* **Zero-Dependency Document Parser:** Created a custom XML extraction pipeline using Python’s standard library `zipfile` and `xml.etree.ElementTree` to parse `.docx` Job Descriptions directly. This ensures the parser never crashes due to missing OS-level Microsoft Word binaries.
* **Anti-Keyword-Stuffing Text Representation:**
  * Conventional parsers concatenate the raw "skills" list first, which rewards candidates who dump hundreds of buzzwords.
  * Our text builder prioritizes **actual career narratives and project achievements** (Title, Company, Duration, Responsibilities) at the beginning of the text embedding window, pushing gamed skills to the bottom.

### 2.2 Anti-Gaming & Honeypot Fraud Detector (`src/fraud_detector.py`)
We designed and implemented a dedicated screening engine to catch common ATS manipulation tactics:
1. **YoE Inflation Check:** Compares the candidate's self-reported "Years of Experience" against the sum of actual durations across their logged jobs. If a candidate claims $>3$ years but the timeline shows a discrepancy $\ge 4.0$ years, an inflation warning is triggered.
2. **Instant Expert Detection:** Identifies candidates who declare skills as "Expert" or "Advanced" but have $0$ months of logged project duration.
3. **Assessment Contradiction Check:** Flags candidates who claim "Expert" status in a skill but scored $< 35\%$ on platform technical assessments.
4. **Tenure Instability / Job Hopping:** Calculates average job tenure; candidates with $\ge 4$ jobs averaging $< 10$ months per role are flagged for turnover risk.
* **Penalty Formulation:**
  $$\text{Multiplier} = \begin{cases} 
  1.00 & \text{if flags} = 0 \text{ (Clean)} \\
  0.65 & \text{if flags} = 1 \text{ (Moderate Caution)} \\
  0.25 & \text{if flags} = 2 \text{ (High Suspicion)} \\
  0.05 & \text{if flags} \ge 3 \text{ (Definite Honeypot / Disqualified)}
  \end{cases}$$

### 2.3 Hybrid Retrieval & Matching Engine (`src/matcher.py`)
To prevent the weaknesses of single-model approaches, we implemented a dual-retrieval pipeline:
* **Dense Semantic Matching (Bi-Encoder):**
  * Utilizes `sentence-transformers/all-MiniLM-L6-v2` (384-dimensional dense embeddings).
  * Implemented an automatic fallback architecture: if `sentence-transformers` is not present, it natively uses PyTorch + HuggingFace `AutoTokenizer`/`AutoModel` with custom mean-pooling and L2-normalization.
  * Captures conceptual synonyms (e.g., matching "vector search index" with "retrieval systems").
* **Lexical Keyword Matching (BM25):**
  * Implements `BM25Okapi` with tokenization, stop-word removal, and length normalization.
  * Includes a pure-Python BM25 fallback implementation to guarantee execution in minimal environments.
  * Catches exact technical terminology (e.g., Docker, Qdrant, Milvus) that dense embeddings can occasionally smooth out.

### 2.4 Multi-Factor Score Fusion & Explainability (`src/ranker.py`)
The final candidate score is computed using a balanced 4-factor composite formula:
$$\text{Base Score} = (0.40 \times S_{\text{semantic}}) + (0.20 \times S_{\text{lexical}}) + (0.20 \times S_{\text{experience}}) + (0.20 \times S_{\text{skill\_depth}})$$
$$\text{Final Score} = \text{round}\Big(\text{Base Score} \times \text{Fraud Penalty Multiplier}, 4\Big)$$

* **Experience Fit Curve:** Evaluates candidate YoE against target JD requirements (ideal 5–9 years), applying a linear decay for under-qualified or severely over-qualified applicants.
* **Skill Trust Score:** Weights skills by declared proficiency (Expert = 1.0, Advanced = 0.8, Intermediate = 0.5, Beginner = 0.2) combined with logged duration.
* **Explainable AI (XAI) Compiler:** Compiles a deterministic, human-readable rationale for every candidate (e.g., *"Moderate Match (6.0 YoE). Semantic relevance: 57%, Keyword overlap: 100%. Verified career history."*).

---

## 3. PR-1 Verification Results & Performance Metrics

We tested the pipeline using the actual Series A Senior AI Engineer Job Description against the 50 candidate benchmark dataset:

* **Execution Speed:** Evaluated and ranked **50 candidate profiles in 9.62 seconds on CPU** (no GPU required).
* **Memory Footprint:** Peak RAM consumption under **500 MB**.
* **Quality Verification:**
  * Candidate `CAND_0000031` (*Ela Singh*, Recommendation Systems Engineer, 6.0 YoE) ranked **#1** with a final score of **0.7799** (Semantic: 56.9%, Lexical: 100.0%, Clean history).
  * Candidates with suspicious profiles or keyword mismatches were appropriately penalized.
  * Output successfully generated in terminal and exported to [ranked_candidates.csv](file:///home/aditya/Desktop/STUDY/FinalYear%20Project/project/ranked_candidates.csv).

---

## 4. Problems Faced During Implementation & How We Solved Them

| # | Challenge / Obstacle Faced | Why It Happened | Engineering Solution Implemented |
|---|---|---|---|
| **1** | **Keyword Stuffing Gaming** | In traditional ATS, candidates who spam skill lists get the highest match scores. | Re-engineered `src/loader.py` to prioritize the candidate's actual job descriptions and project narratives in the text embedding window, placing raw skill lists at the bottom. |
| **2** | **Heavy Dependencies & CUDA Bloat** | Installing PyTorch often pulls $>1.5\text{ GB}$ of unnecessary CUDA/NVIDIA GPU binaries on CPU machines. | Built the pipeline around CPU-optimized lightweight models (`all-MiniLM-L6-v2`) and engineered standard library fallbacks (pure Python BM25 and XML docx parser). |
| **3** | **Lexical vs. Semantic Tradeoff** | Bi-encoders capture general topics but miss rare technical acronyms (e.g., Qdrant, Milvus); pure BM25 fails completely on synonyms. | Designed a hybrid fusion model: $40\%$ dense bi-encoder similarity $+ 20\%$ BM25 lexical score to capture both broad concepts and exact technical keywords. |
| **4** | **Unstructured Document Inconsistencies** | Real-world job descriptions come in varied formats (.docx, .txt), often causing third-party libraries to fail. | Implemented custom XML parsing directly from the `.docx` archive, eliminating dependency on Microsoft Office binaries. |
| **5** | **Balancing Fraud Detection Sensitivity** | Overly aggressive rules could penalize legitimate candidates (e.g., career switchers or self-taught developers). | Implemented tiered multiplicative penalties ($1.0 \rightarrow 0.65 \rightarrow 0.25 \rightarrow 0.05$) rather than hard disqualification, allowing minor anomalies to be noted without total rejection. |

---

## 5. What We Will Implement Next (Roadmap for PR-2, PR-3 & Final)

Having established a verified baseline algorithm in PR-1, our remaining 8-month development roadmap is divided as follows:

```
┌──────────────────────────┐    ┌──────────────────────────┐    ┌──────────────────────────┐
│   PR-2 (Months 2–4)      │    │   PR-3 (Months 5–6)      │    │   Final (Months 7–8)     │
│ Full-Stack Portal + PDF  │───►│ Cross-Encoder Reranking  │───►│ Agentic Automation +     │
│ Intake & Recruiter UI    │    │ + NLI Logical Gates      │    │ Thesis Dissertation      │
└──────────────────────────┘    └──────────────────────────┘    └──────────────────────────┘
```

### 5.1 Phase 2 (Target for PR-2 Milestone)
1. **Full-Stack Recruiter & Applicant Web Portal:**
   * **Frontend:** Responsive React / Tailwind dashboard allowing companies to create job posts, manage application pipelines, and view ranked candidates.
   * **Applicant Intake:** Public application page where candidates can apply and upload raw PDF resumes.
2. **Raw PDF Resume Ingestion Engine:**
   * Integrate PDF text extraction (`pdfplumber` / `pypdf`) with automated section splitting (Experience, Education, Skills).
3. **Database Integration:**
   * Set up PostgreSQL / SQLite database models for Jobs, Applicants, Match Scores, and Audit Flags.

### 5.2 Phase 3 (Target for PR-3 Milestone)
1. **Cross-Encoder Neural Reranking:**
   * Integrate `cross-encoder/ms-marco-MiniLM-L-6-v2` to rerank the top candidates. Unlike bi-encoders that encode query and document separately, cross-encoders perform full cross-attention over all tokens, significantly boosting ranking quality (NDCG@10).
2. **Zero-Shot Natural Language Inference (NLI) Gate:**
   * Integrate `nli-deberta-v3-small` to verify hard logical constraints (e.g., candidate willingness to relocate vs. onsite job mandates) to eliminate false semantic matches.
3. **Career Trajectory Scoring:**
   * Add company-tier analysis (Product startup experience vs. IT services consulting ratio) and promotion velocity metrics.

### 5.3 Phase 4 (Target for Final Viva & Defense)
1. **Agentic AI Workflow Integration:**
   * **Autonomous Resume Auditor Agent:** Generates audit flags and cross-checks portfolio links.
   * **Technical Interview Co-Pilot Agent:** Auto-generates candidate-specific technical interview questions based on their submitted projects.
2. **Comprehensive Research Evaluation:**
   * Benchmark ranking metrics (NDCG@10, Mean Reciprocal Rank) comparing Baseline BM25, Bi-Encoder, and Hybrid + Cross-Encoder.
3. **Final Project Dissertation:**
   * Complete B.Tech Major Project Thesis Report according to university guidelines.
