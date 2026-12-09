"""Hire Sense demo service: a small FastAPI app around the v2 ranking engine.

    cd project && .venv/bin/uvicorn app.api:app --port 8000        # then open http://127.0.0.1:8000

No login, no database (Phase-I demo). The recruiter page in app/static/ calls the JSON API below; the same API
is what the Phase-II portal will extend (PostgreSQL, PDF intake, feedback).

  GET  /api/health                       service + pool status
  GET  /api/pools                        candidate pools that can be searched
  GET  /api/sample-jobs                  ready-made job descriptions (benchmark JDs)
  POST /api/parse    {jd_text}           what the engine understood from a job description
  POST /api/rank     {jd_text, pool, top_n}   ranked shortlist with explanations, flags, availability
  GET  /api/candidates/{pool}/{id}       full profile of one candidate

Engines take ~15 s (synthetic 100K, warm embedding cache) to build, so they are built in a background thread at
startup; until a pool is ready, /api/rank answers 503 and the page shows "loading".
"""

from __future__ import annotations

import dataclasses
import threading
import time
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
STATIC = Path(__file__).resolve().parent / "static"
MAX_JD_CHARS = 20_000


# ---------------------------------------------------------------------------------------------- pools
@dataclasses.dataclass
class Pool:
    key: str
    label: str
    description: str
    loader: Callable[[], list]
    include_titles: bool = True
    sample_dir: Path | None = None
    weights: dict | None = None      # None -> hiresense/data_files/weights.json (tuned on the synthetic benchmark dev JDs)
    status: str = "waiting"          # waiting | loading | ready | error
    error: str = ""
    engine: object = None
    by_id: dict = dataclasses.field(default_factory=dict)
    size: int = 0
    flagged: int = 0
    build_seconds: float = 0.0


def default_pools() -> dict[str, Pool]:
    from hiresense.data import kaggle_pool, synthetic_pool
    from hiresense.pipeline import DEFAULT_WEIGHTS
    return {
        "synthetic": Pool("synthetic", "Synthetic candidates (100K)",
                       "Synthetic profiles from the original challenge dataset, with platform signals.",
                       synthetic_pool, include_titles=True, sample_dir=ROOT / "benchmark" / "labeling" / "jds"),
        # job titles are removed for this pool, the same setting as the real-résumé benchmark (results.md §4)
        "resumes": Pool("resumes", "Real résumés (17.9K, Kaggle)",
                        "De-duplicated real résumés (Kaggle 'Resume Dataset - Structured'); job titles hidden.",
                        lambda: kaggle_pool()[0], include_titles=False,
                        sample_dir=ROOT / "benchmark" / "labeling" / "jds_kaggle",
                        weights=dict(DEFAULT_WEIGHTS)),   # the setting measured in results.md §4
    }


def build_pool(p: Pool, lock: threading.Lock) -> None:
    from hiresense.pipeline import Engine
    p.status = "loading"
    try:
        t = time.time()
        cands = p.loader()
        with lock:                       # encoders share one on-disk cache; never build while ranking
            eng = Engine(cands, include_titles=p.include_titles)
        p.engine, p.by_id = eng, {c.candidate_id: c for c in cands}
        p.size, p.flagged = len(cands), sum(1 for f in eng.flags if f)
        p.build_seconds = round(time.time() - t, 1)
        p.status = "ready"
    except Exception as e:               # keep the service up; report the error on /api/pools
        p.status, p.error = "error", f"{type(e).__name__}: {e}"


# ---------------------------------------------------------------------------------------------- schemas
class JDIn(BaseModel):
    jd_text: str = Field(..., min_length=20, max_length=MAX_JD_CHARS)


class RankIn(JDIn):
    pool: str = "synthetic"
    top_n: int = Field(50, ge=1, le=200)


def _jsonable(x):
    if isinstance(x, date):
        return x.isoformat()
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    return x


def spec_view(spec) -> dict:
    reqs = {k: [r.text for r in spec.requirements if r.kind == k] for k in ("must", "duty", "nice", "not")}
    return {"title": spec.title, "requirements": reqs, "skills_must": spec.skills_must,
            "skills_nice": spec.skills_nice, "yoe_min": spec.yoe_min, "yoe_max": spec.yoe_max,
            "locations": spec.locations, "relocation_ok": spec.relocation_ok, "work_modes": spec.work_modes,
            "notice_max_days": spec.notice_max_days}


# ---------------------------------------------------------------------------------------------- app
def create_app(pools: dict[str, Pool] | None = None, preload: bool = True) -> FastAPI:
    pools = pools if pools is not None else default_pools()
    lock = threading.Lock()

    def preload_all():
        for p in pools.values():
            build_pool(p, lock)

    @asynccontextmanager
    async def lifespan(_app):
        if preload:
            threading.Thread(target=preload_all, daemon=True, name="pool-builder").start()
        yield

    app = FastAPI(title="Hire Sense API", version="0.2.0", lifespan=lifespan,
                  description="Rank candidates against any job description (Phase-I demo, no login).")
    app.state.pools, app.state.lock = pools, lock

    def ready_pool(key: str) -> Pool:
        p = pools.get(key)
        if p is None:
            raise HTTPException(404, f"unknown pool '{key}'")
        if p.status != "ready":
            raise HTTPException(503, f"pool '{key}' is {p.status}" + (f": {p.error}" if p.error else ""))
        return p

    @app.get("/api/health")
    def health():
        return {"ok": True, "pools": {k: p.status for k, p in pools.items()}}

    @app.get("/api/pools")
    def list_pools():
        return [{"key": p.key, "label": p.label, "description": p.description, "status": p.status,
                 "error": p.error, "size": p.size, "flagged": p.flagged, "build_seconds": p.build_seconds}
                for p in pools.values()]

    @app.get("/api/sample-jobs")
    def sample_jobs():
        out = []
        for p in pools.values():
            if not p.sample_dir or not p.sample_dir.exists():
                continue
            for f in sorted(p.sample_dir.glob("*.md")):
                text = f.read_text(encoding="utf-8")
                first = next((l.strip("# ").strip() for l in text.splitlines() if l.strip()), f.stem)
                title = first.split(":", 1)[-1].strip() if first.lower().startswith("job description") else first
                out.append({"id": f"{p.key}/{f.stem}", "pool": p.key, "title": title[:80], "text": text})
        return out

    @app.post("/api/parse")
    def parse_jd(body: JDIn):
        from hiresense.jd.parser import parse
        return spec_view(parse(body.jd_text))

    @app.post("/api/rank")
    def rank(body: RankIn):
        p = ready_pool(body.pool)
        t = time.time()
        with lock:
            res = p.engine.rank(body.jd_text, top_n=body.top_n, weights=p.weights, explain=True)
        for row in res.rows:             # display only: résumé pools may have no current title field
            c = p.by_id[row["candidate_id"]]
            row["name"] = row["name"] or next((e.title for e in c.experiences if e.title), "") or c.headline
        return {"pool": p.key, "pool_size": p.size, "elapsed_ms": int((time.time() - t) * 1000),
                "job": spec_view(res.spec), "results": _jsonable(res.rows)}

    @app.get("/api/candidates/{pool}/{candidate_id}")
    def candidate(pool: str, candidate_id: str):
        p = ready_pool(pool)
        c = p.by_id.get(candidate_id)
        if c is None:
            raise HTTPException(404, f"no candidate '{candidate_id}' in pool '{pool}'")
        i = p.engine.ids.index(candidate_id)
        d = _jsonable(dataclasses.asdict(c))
        d["integrity_flags"] = [{"code": f.code, "severity": f.severity, "message": f.message}
                                for f in p.engine.flags[i]]
        if not p.include_titles:         # keep the page consistent with what the engine was allowed to see
            d["note"] = "Job titles were hidden from the ranking engine for this pool; shown here for reference."
        return d

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


app = create_app()
