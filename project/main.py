#!/usr/bin/env python3
"""
main.py - SmartHire Candidate Ranking & Screening CLI Entrypoint.

Usage:
  python main.py
  python main.py --candidates dataset/sample_candidates.json --jd dataset/job_description.docx
  python main.py --candidates dataset/candidates.jsonl --limit 50 --out my_results.csv
"""

import argparse
import csv
import os
import sys
import time
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.loader import load_job_description, load_candidates
from src.ranker import CandidateRanker


def find_default_file(filename_candidates: list[str]) -> Path:
    """Helper to locate default dataset files whether relative or in dataset folder."""
    for fn in filename_candidates:
        p = Path(fn)
        if p.exists():
            return p
        p_rel = PROJECT_ROOT / fn
        if p_rel.exists():
            return p_rel
    # Fallback search inside dataset/
    for fn in filename_candidates:
        found = list(PROJECT_ROOT.glob(f"**/{Path(fn).name}"))
        if found:
            return found[0]
    return Path(filename_candidates[0])


def parse_args():
    default_jd = find_default_file([
        "sample_data/job_description.docx",
        "dataset/[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/job_description.docx",
        "dataset/job_description.docx",
    ])
    default_cands = find_default_file([
        "sample_data/sample_candidates.json",
        "dataset/[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/sample_candidates.json",
        "dataset/sample_candidates.json",
    ])

    parser = argparse.ArgumentParser(
        description="SmartHire - AI-Based Candidate Screening & Ranking"
    )
    parser.add_argument(
        "--candidates", "-c",
        default=str(default_cands),
        help=f"Path to candidate profiles JSON/JSONL (default: {default_cands})"
    )
    parser.add_argument(
        "--jd", "-j",
        default=str(default_jd),
        help=f"Path to Job Description .docx or .txt (default: {default_jd})"
    )
    parser.add_argument(
        "--out", "-o",
        default="ranked_candidates.csv",
        help="Path for output CSV report (default: ranked_candidates.csv)"
    )
    parser.add_argument(
        "--top-n", "-n",
        type=int,
        default=10,
        help="Number of top candidates to display in terminal summary (default: 10)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of candidates to process from dataset (optional)"
    )
    return parser.parse_args()


def export_csv(results: list[dict], output_path: str):
    """Exports ranked candidate list to CSV."""
    fieldnames = [
        "rank", "candidate_id", "name", "current_title", "yoe",
        "final_score", "semantic_score", "lexical_score",
        "fraud_penalty", "fraud_warnings", "reasoning"
    ]
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            row = r.copy()
            row["fraud_warnings"] = " | ".join(r["fraud_warnings"])
            writer.writerow(row)


def main():
    args = parse_args()

    print("=" * 80)
    print("  SmartHire: AI-Based Smart Hiring and Recruitment Portal")
    print("  Intelligent Candidate Screening & Anti-Fraud Evaluation")
    print("=" * 80)

    # 1. Load Job Description
    print(f"\n[1/3] Loading Job Description: {args.jd}")
    t0 = time.time()
    try:
        jd_text = load_job_description(args.jd)
        print(f"      Successfully extracted JD text ({len(jd_text):,} characters) in {time.time()-t0:.2f}s")
    except Exception as e:
        print(f"      ERROR loading JD: {e}")
        sys.exit(1)

    # 2. Load Candidates
    print(f"\n[2/3] Ingesting Candidates: {args.candidates}")
    t0 = time.time()
    try:
        candidates = load_candidates(args.candidates, limit=args.limit)
        print(f"      Loaded {len(candidates):,} candidate profiles in {time.time()-t0:.2f}s")
    except Exception as e:
        print(f"      ERROR loading candidates: {e}")
        sys.exit(1)

    if not candidates:
        print("      No candidates found to evaluate.")
        sys.exit(0)

    # 3. Execute Ranking & Anomaly Screening
    print(f"\n[3/3] Running Hybrid Ranking & Anomaly Screening Engine ...")
    t0 = time.time()
    ranker = CandidateRanker(target_yoe_min=5.0, target_yoe_max=9.0)
    ranked_results = ranker.rank_candidates(jd_text, candidates)
    ranking_time = time.time() - t0
    print(f"      Evaluated & ranked {len(ranked_results):,} profiles in {ranking_time:.2f}s")

    # 4. Display Summary Table
    print("\n" + "=" * 80)
    print(f"  TOP {min(args.top_n, len(ranked_results))} SHORTLISTED CANDIDATES")
    print("=" * 80)
    header = f"{'Rank':<5} {'Candidate ID':<15} {'Score':<8} {'Sem %':<7} {'Lex %':<7} {'YoE':<6} {'Fraud Warnings':<25}"
    print(header)
    print("-" * 80)

    for item in ranked_results[:args.top_n]:
        warn = item["fraud_warnings"][0][:23] + ".." if item["fraud_warnings"] else "None (Clean)"
        line = (
            f"{item['rank']:<5} "
            f"{item['candidate_id']:<15} "
            f"{item['final_score']:<8.4f} "
            f"{item['semantic_score']*100:<7.1f} "
            f"{item['lexical_score']*100:<7.1f} "
            f"{item['yoe']:<6.1f} "
            f"{warn:<25}"
        )
        print(line)

    print("-" * 80)

    # 5. Export to CSV
    export_csv(ranked_results, args.out)
    print(f"\n[+] Full evaluation exported to: {args.out}")
    print(f"[+] Total execution time: {time.time()-t0:.2f}s\n")


if __name__ == "__main__":
    main()
