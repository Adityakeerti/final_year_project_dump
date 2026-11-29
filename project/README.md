<div align="center">

# SmartHire Portal
### AI-Powered Candidate Discovery & Screening Platform

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![PyTorch](https://img.shields.io/badge/PyTorch-CPU%20Compatible-orange.svg)](https://pytorch.org/)
[![HuggingFace](https://img.shields.io/badge/HuggingFace-Transformers-yellow.svg)](https://huggingface.co/)
[![Major Project](https://img.shields.io/badge/Project-B.Tech%20CSE%202026--27-purple.svg)]()

*Shifting automated recruitment from rigid keyword matching to context-aware semantic evaluation and anti-fraud verification.*

</div>

---

## 📌 Problem Overview

Conventional Applicant Tracking Systems (ATS) rely primarily on exact keyword frequency. This approach creates two major bottlenecks:

1. **Keyword-Stuffing Vulnerability:** Unqualified candidates easily game automated filters by dumping trending buzzwords into their resumes.
2. **False Rejections of Genuine Talent:** Highly qualified candidates who describe their projects in natural or alternative phrasing are unfairly disqualified.
3. **Resume Inflation & Fraud:** Unverified claims, zero-duration "expert" skills, and timeline contradictions slip past standard parsers.

**SmartHire** solves this by combining **Dense Bi-Encoder Semantic Retrieval** with **BM25 Lexical Matching** and an **Anti-Fraud Honeypot Screening Engine**.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    JD[Job Description .docx/.txt] --> Ingest[Document Parser & Normalizer]
    Resumes[Candidate Profiles .json/.jsonl] --> Ingest

    Ingest --> TextBuilder[Narrative Text Representation]
    
    subgraph Hybrid_Retrieval ["Hybrid Retrieval & Scoring"]
        TextBuilder --> BiEnc["Semantic Bi-Encoder (all-MiniLM-L6-v2) - 40%"]
        TextBuilder --> BM25["Lexical Matcher (BM25Okapi) - 20%"]
        TextBuilder --> ExpFit["Experience Curve Fit (YoE) - 20%"]
        TextBuilder --> SkillTrust["Skill Depth & Duration - 20%"]
    end

    subgraph Fraud_Detection ["Authenticity & Honeypot Shield"]
        Resumes --> FraudAudit["Anti-Fraud Engine"]
        FraudAudit --> Check1["1. YoE Timeline Inflation"]
        FraudAudit --> Check2["2. Instant 0-Month Expert Skills"]
        FraudAudit --> Check3["3. Assessment Contradictions"]
        FraudAudit --> Check4["4. Rapid Job Hopping"]
        Check1 & Check2 & Check3 & Check4 --> Penalty["Tiered Penalty Multiplier (0.05 - 1.0)"]
    end

    Hybrid_Retrieval --> Fusion["Multi-Factor Score Fusion"]
    Penalty --> Fusion
    Fusion --> Ranker["Tie-Breaking & Sorting"]
    Ranker --> XAI["Deterministic Reasoner"]
    XAI --> Output["Ranked Candidate Shortlist (CSV / Dashboard)"]
```

---

## ✨ Key Features

- **Anti-Keyword-Stuffing Parser:** Prioritizes actual career titles, company tenures, and project narratives in the text embedding window, pushing isolated skill lists to the bottom.
- **Hybrid Scoring Core:**
  - **Semantic (40%):** Sentence-BERT embeddings capture conceptual alignment (e.g., recognizing that "dense vector retrieval with FAISS" matches "Information Retrieval" requirements).
  - **Lexical BM25 (20%):** Guarantees exact matches for critical technical frameworks (Docker, PyTorch, Qdrant).
  - **Experience Fit (20%):** Matches candidate experience curve against target JD requirements.
  - **Skill Depth & Trust (20%):** Evaluates declared proficiency weighted by logged project duration.
- **Honeypot & Anomaly Detection:** Actively flags discrepancies between claimed YoE and career history, unverified expert claims, and assessment contradictions.
- **Transparent Explainability:** Every ranked profile includes clear, human-readable rationale explaining match percentages and warning flags.
- **CPU-Optimized Low Latency:** Evaluates 50 candidates in **< 10 seconds** on standard CPU hardware without requiring GPU acceleration.

---

## 🚀 Quick Start

### 1. Clone & Setup Environment

```bash
git clone https://github.com/Adityakeerti/smarthire-portal.git
cd smarthire-portal

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Run Candidate Evaluation (Demo in ~2 seconds)

By default, the script automatically picks up the included `sample_candidates.json` and `job_description.docx` from `sample_data/`:

```bash
python main.py
```

### 3. Custom Evaluation Run

You can evaluate any custom job description or candidate file:

```bash
python main.py \
  --candidates sample_data/sample_candidates.json \
  --jd sample_data/job_description.docx \
  --out ranked_candidates.csv \
  --top-n 10
```

---

## 📊 Sample Output (Console Summary)

```text
================================================================================
  SmartHire: AI-Based Smart Hiring and Recruitment Portal
  Intelligent Candidate Screening & Anti-Fraud Evaluation
================================================================================

[1/3] Loading Job Description: sample_data/job_description.docx
      Successfully extracted JD text (9,564 characters) in 0.00s

[2/3] Ingesting Candidates: sample_data/sample_candidates.json
      Loaded 50 candidate profiles in 0.00s

[3/3] Running Hybrid Ranking & Anomaly Screening Engine ...
      Evaluated & ranked 50 profiles in 9.62s

================================================================================
  TOP 10 SHORTLISTED CANDIDATES
================================================================================
Rank  Candidate ID    Score    Sem %   Lex %   YoE    Fraud Warnings           
--------------------------------------------------------------------------------
1     CAND_0000031    0.7799   56.9    100.0   6.0    None (Clean)             
2     CAND_0000001    0.6237   54.4    38.6    6.9    None (Clean)             
3     CAND_0000014    0.6123   59.9    26.4    8.4    None (Clean)             
4     CAND_0000010    0.6042   55.4    49.4    4.6    None (Clean)             
5     CAND_0000043    0.5941   52.2    28.6    8.3    None (Clean)             
6     CAND_0000025    0.5733   55.0    29.1    7.3    None (Clean)             
7     CAND_0000038    0.5717   57.9    23.9    6.7    None (Clean)             
8     CAND_0000015    0.5710   55.0    21.9    5.4    None (Clean)             
9     CAND_0000032    0.5691   55.1    24.6    8.1    None (Clean)             
10    CAND_0000018    0.5627   56.5    22.8    6.6    None (Clean)             
--------------------------------------------------------------------------------

[+] Full evaluation exported to: ranked_candidates.csv
```

---

## 📂 Project Structure

```
smarthire-portal/
├── main.py                     # CLI entrypoint for candidate evaluation
├── requirements.txt            # Core dependencies (CPU compatible)
├── sample_data/                # Standalone sample data for instant testing
│   ├── job_description.docx    # Sample Series A AI Engineer JD
│   └── sample_candidates.json  # 50 benchmark candidate profiles
├── src/
│   ├── __init__.py
│   ├── loader.py               # Robust .docx XML parser & narrative builder
│   ├── fraud_detector.py       # 4-factor authenticity & honeypot screening
│   ├── matcher.py              # Hybrid retrieval (all-MiniLM-L6-v2 + BM25)
│   └── ranker.py               # Multi-factor score fusion & reasoning compiler
└── README.md
```

---

## 📈 Roadmap & Milestones

- [x] **PR-1 (Current Milestone):**
  - Standardized JSON/JSONL candidate schemas and `.docx` parser.
  - Baseline Hybrid Ranking pipeline (Sentence-BERT + BM25).
  - Honeypot screening engine detecting timeline and skill anomalies.
  - Instant CLI tool with CSV export (<10s runtime on CPU).
- [ ] **PR-2 (Upcoming):**
  - Full-stack Recruiter & Applicant Web Portal (React + FastAPI).
  - Raw PDF resume intake and automatic section parsing.
  - Relational database integration (PostgreSQL) for jobs and applications.
- [ ] **PR-3 (Upcoming):**
  - Cross-Encoder deep neural reranker (`ms-marco-MiniLM-L-6-v2`) on top candidates.
  - Zero-Shot Natural Language Inference (NLI via `nli-deberta-v3-small`) for logical constraint verification (work mode, relocation).
- [ ] **Final Defense:**
  - Autonomous AI Agents: Resume Auditor Agent & Interview Question Co-Pilot.
  - Comprehensive benchmark evaluation (NDCG@10, MRR).

---

## 📚 Datasets & References

- **Kaggle Structured Resume Dataset:** [Kaggle Dataset](https://www.kaggle.com/datasets/suriyaganesh/resume-dataset-structured)
- **Large-Scale Candidate Benchmark Archive:** [Candidate Benchmark Dataset](https://drive.google.com/file/d/1MfD47XvVdRKBGRAyzGOxDCEf2ve96Jjo/view?usp=drive_link)
- **Model Checkpoints:**
  - `sentence-transformers/all-MiniLM-L6-v2` (Bi-Encoder)
  - `cross-encoder/ms-marco-MiniLM-L-6-v2` (Cross-Encoder, Phase 2)
  - `cross-encoder/nli-deberta-v3-small` (Logical NLI, Phase 2)

---

## 👥 Authors & Academic Context

* **Aditya Keerti** ([@Adityakeerti](https://github.com/Adityakeerti))
* **Degree:** Bachelor of Technology in Computer Science & Engineering (B.Tech CSE)
* **Academic Year:** 2026–2027
* **Project Type:** Major Final Year Capstone Project

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
