"""Job descriptions used to reproduce the synthetic benchmark."""

from pathlib import Path

from hiresense.data import SYNTHETIC_DIR

JOBS = Path(__file__).resolve().parent / "labeling" / "jds"


def job_text(jd: str) -> str:
    # JD1's exact source wording affects the whole-JD baselines. The demo uses
    # the neutral copy in JOBS, alongside the other three unchanged samples.
    path = SYNTHETIC_DIR / "benchmark_jd1.md" if jd == "JD1" else next(JOBS.glob(f"{jd}_*.md"))
    return path.read_text(encoding="utf-8")


def load_jds() -> dict[str, str]:
    return {p.stem.split("_")[0]: job_text(p.stem.split("_")[0]) for p in sorted(JOBS.glob("JD*.md"))}
