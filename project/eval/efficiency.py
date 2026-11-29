"""Measure v2 efficiency on the 100K pool: load, engine build (warm embedding cache), per-JD ranking, peak RAM.

  python -m eval.efficiency   -> eval/results/efficiency.md
"""

from __future__ import annotations

import os
import platform
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.baselines import load_jds  # noqa: E402
from hiresense.data import redrob_pool  # noqa: E402
from hiresense.pipeline import Engine, load_weights  # noqa: E402


def main():
    t = time.time()
    pool = redrob_pool()
    t_load = time.time() - t
    t = time.time()
    eng = Engine(pool)
    t_build = time.time() - t
    times = {}
    for jd, text in load_jds().items():
        t = time.time()
        eng.rank(text, top_n=100, weights=load_weights(), explain=True)
        times[jd] = time.time() - t
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    md = ["### Efficiency (v2, Redrob 100K pool, CPU only)", "",
          f"- Machine: {platform.processor() or platform.machine()}, {os.cpu_count()} logical CPUs, Python {platform.python_version()}",
          f"- Load 100K candidates (pickle cache): {t_load:.1f} s",
          f"- Engine build with warm embedding cache ({len(eng.chunk_texts):,} unique chunks): {t_build:.1f} s "
          "(cold build incl. embedding all chunks was measured at ~219 s on 26 Nov while other jobs shared the CPU)",
          "- Rank 100K + explain top-100 per JD: " + ", ".join(f"{k} {v:.1f} s" for k, v in times.items()),
          f"- Peak RAM (whole process): {peak_mb:,.0f} MB"]
    (ROOT / "eval" / "results" / "efficiency.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
