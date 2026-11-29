# Progress Report 1 (PR-1) Presentation Deck
## Project: AI-Based Smart Hiring and Recruitment Portal
**Major Project 2026–27 | Department of Computer Science & Engineering**

---

### Executive Overview & Business/Tech Context

#### 1. The Core Vision
A dual-sided recruitment management platform designed to transition modern hiring from **rigid keyword matching** to **context-aware semantic matching and anti-fraud verification**.

#### 2. End-to-End System Workflow
$$\text{Job Posted by Company} \longrightarrow \text{Candidate Submits Resume} \longrightarrow \text{AI Screening \& Fraud Audit} \longrightarrow \text{Smart Recruiter Dashboard}$$

#### 3. B2B SaaS Business & Viability Model
* **Target Audience:** Tech startups, SMBs, and mid-sized IT consulting firms lacking dedicated high-volume HR screening operations.
* **Monetization Structure:**
  * **Freemium Tier:** 1 active job post with basic matching for up to 50 resumes (zero-barrier onboarding).
  * **Pro Subscription (Monthly / Annual):** Unlimited job postings, full anti-fraud honeypot auditing, and exportable shortlist reports.
  * **API Drop-in Integration:** Webhooks connecting directly with external HR tools and applicant pipelines.
* **Candidate-Side Advantage:**
  * Replaces black-box automated rejections with holistic project evaluation. Candidates with genuine hands-on experience are recognized even without stuffing exact trending buzzwords.

---

## 5-Slide Presentation Deck

---

### Slide 1: Project Title & Problem Statement

#### Slide Content:
* **Project Title:** **AI-Based Smart Hiring and Recruitment Portal**
* **The Industry Bottleneck:**
  * **Recruiter Overload:** Popular job openings attract 300–1000+ resumes. Recruiters spend over 60% of their bandwidth manually scanning applications.
  * **The "Keyword Spamming" Trap:** Existing Applicant Tracking Systems (ATS) rely primarily on exact string overlap. Unqualified candidates game filters by copy-pasting buzzwords, while qualified candidates using natural phrasing are filtered out.
  * **Resume Inflation & Fraud:** Unverified claims, zero-duration "expert" skills, and timeline contradictions regularly bypass simple parsers.
* **Proposed Solution:**
  * An integrated hiring portal backed by a semantic evaluation engine that validates actual project depth, cross-checks career consistency, and provides explainable candidate rankings.

> **Speaker Notes:**  
> *"Good morning, Respected Evaluators. Today we are presenting our Major Project: 'AI-Based Smart Hiring and Recruitment Portal'.  
> Rather than building a generic resume parser or simple CRUD website, our objective is to solve a pressing industry challenge: recruiters are inundated with hundreds of applications, and traditional ATS systems fail because candidates easily game them with keyword stuffing. Our portal introduces semantic understanding and fraud detection to identify genuine talent."*

---

### Slide 2: End-to-End Workflow & Business Architecture

#### Slide Content:
* **System Architecture & Flow:**
  ```mermaid
  flowchart LR
      A[Company Posts Job] --> B[Candidates Submit Resumes]
      B --> C[AI Screening & Audit Engine]
      C --> D[Ranked Dashboard & Fraud Flags]
      D --> E[Recruiter Hires Smartly]
  ```
* **Core Portal Modules:**
  * **Recruiter Portal:** Job creation wizard, applicant pipeline tracking, and audited candidate scorecards.
  * **Candidate Submission Portal:** Responsive resume ingestion and application tracker.
  * **Intelligent Evaluation Core:** Dense semantic embedding matching, skill-experience verification, and anomaly detection.
* **Commercial & Business Viability:**
  * **B2B SaaS Model:** Freemium tier for early-stage startups; Pro tiers for automated high-volume screening.
  * **Modular Integration:** API-ready architecture capable of integrating with existing HRMS platforms.

> **Speaker Notes:**  
> *"Our project is structured as an end-to-end recruitment management ecosystem. Companies post openings, applicants apply through a clean portal, and the backend engine processes the applications.  
> Crucially, this is framed as a viable B2B SaaS product for startups and growing companies who cannot afford enterprise tools like Workday or Lever, but still need intelligent, fraud-resistant screening."*

---

### Slide 3: Research Focus: Solving What Traditional ATS Misses

#### Slide Content:
* **Current Explorations & Technical Challenges:**
  * **1. Semantic Context vs. Naive Keywords:**
    * Evaluating transformer-based embeddings (Sentence-BERT / `all-MiniLM-L6-v2`) to capture context in project descriptions (e.g., recognizing that "dense vector retrieval with FAISS" directly fulfills "Information Retrieval" requirements).
  * **2. Adversarial Resume Gaming (Honeypot Detection):**
    * Formulating rule-based and statistical anomaly checks to detect inflated claims (e.g., claiming expert-level proficiency with zero recorded project months, or experience timelines exceeding career age).
  * **3. Transparent & Explainable Decision-Making:**
    * Designing structured, fact-grounded explanation templates so recruiters see *why* a candidate is shortlisted (e.g., strong experience alignment + verified project tenure) rather than trusting an opaque black-box score.

> **Speaker Notes:**  
> *"In our research and exploratory phase, we are addressing three key gaps where standard ATS software fails.  
> First, semantic understanding over keyword matching. Second, active anti-gaming checks to catch 'honeypot' resumes where buzzwords are spammed without genuine project experience. And third, explainability—giving hiring managers clear, transparent rationales for every recommendation."*

---

### Slide 4: Work Done Till Now (PR-1 Milestone)

#### Slide Content:
* **Key Milestones Achieved:**
  * ✅ **Dataset Acquisition & Preprocessing:**
    * Acquired and analyzed open benchmark datasets (Kaggle structured resume datasets and large-scale 100K candidate benchmark archives).
  * ✅ **Candidate & Job Schema Definition:**
    * Standardized the unified data model: parsing experience history, skill levels, education, and platform behavioral signals into clean JSON structures.
  * ✅ **Baseline Text-Matching Experiments:**
    * Implemented and tested baseline text extraction and vector similarity scripts on sample resumes to evaluate semantic accuracy versus lexical frequency.
  * ✅ **System Architecture & Wireframes:**
    * Finalized the 3-tier system design (Client UI $\rightarrow$ REST API Service $\rightarrow$ AI Screening Pipeline) and database relational schema.

> **Speaker Notes:**  
> *"For our initial PR-1 milestone, we have completed dataset acquisition from Kaggle and open benchmark sources, established standardized JSON schemas for candidate profiles and job requirements, and conducted exploratory baseline tests comparing lexical matching against dense semantic representations. We have also drafted the complete system architecture and wireframes for the portal."*

---

### Slide 5: Current Explorations & Roadmap for PR-2

#### Slide Content:
* **Active Explorations:**
  * Benchmarking lightweight, CPU-efficient transformer models (`all-MiniLM-L6-v2`) for low-latency batch candidate ranking.
  * Experimenting with weighted scoring balancing skill trust, career trajectory stability, and tenure.
* **Target Deliverables for PR-2:**
  * **Portal Development:** Construct the full-stack web portal (job posting forms, applicant submission dashboard, candidate review tables).
  * **Engine Integration:** Connect the tested AI screening and anomaly detection modules to the backend API.
  * **Live Testing:** Conduct end-to-end testing with sample job postings and multi-candidate batch evaluations.

> **Speaker Notes:**  
> *"Currently, we are fine-tuning our scoring formulas and testing CPU-friendly models to ensure near real-time screening.  
> For Progress Report 2 (PR-2), our focus will be implementing the full-stack web application, connecting our tested AI screening engine to the backend, and presenting a live, working portal with end-to-end candidate shortlisting."*
