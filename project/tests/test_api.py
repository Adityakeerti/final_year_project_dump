"""API tests on a tiny pool (no 100K build): parse, rank, candidate detail, errors."""

import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.api import Pool, build_pool, create_app  # noqa: E402
from hiresense.schema import Candidate, Experience, Signals, Skill  # noqa: E402

JD = """Senior Data Engineer
Must have
- 5+ years building batch and streaming data pipelines with Spark and Kafka.
- Strong SQL and data modelling on a cloud warehouse such as Snowflake or BigQuery.
Location: Bengaluru (hybrid). Notice period up to 60 days."""


def _cands():
    return [
        Candidate("C1", "test", current_title="Data Engineer", location="Bengaluru", country="India",
                  years_experience=6, experiences=[Experience("Data Engineer", "Acme",
                  "Built streaming pipelines with Kafka and Spark; modelled data in Snowflake with SQL.")],
                  skills=[Skill("Spark"), Skill("Kafka")], signals=Signals(notice_period_days=30)),
        Candidate("C2", "test", current_title="Graphic Designer", location="Pune", country="India",
                  years_experience=4, experiences=[Experience("Graphic Designer", "Studio",
                  "Designed brand identities and marketing material in Illustrator.")],
                  skills=[Skill("Spark"), Skill("Kafka"), Skill("Snowflake")], signals=Signals(notice_period_days=90)),
    ]


@pytest.fixture(scope="module")
def client():
    pool = Pool("tiny", "Tiny", "test pool", _cands)
    build_pool(pool, threading.Lock())
    assert pool.status == "ready", pool.error
    pending = Pool("later", "Later", "not built", _cands)
    with TestClient(create_app({"tiny": pool, "later": pending}, preload=False)) as c:
        yield c


def test_health_and_pools(client):
    assert client.get("/api/health").json()["pools"] == {"tiny": "ready", "later": "waiting"}
    assert {p["key"] for p in client.get("/api/pools").json()} == {"tiny", "later"}


def test_parse(client):
    j = client.post("/api/parse", json={"jd_text": JD}).json()
    assert j["requirements"]["must"] and j["notice_max_days"] == 60


def test_rank_orders_by_described_work(client):
    r = client.post("/api/rank", json={"jd_text": JD, "pool": "tiny", "top_n": 2}).json()
    assert [x["candidate_id"] for x in r["results"]] == ["C1", "C2"]   # skills-list stuffing loses
    row = r["results"][0]
    assert {"fit", "explanation", "gaps", "integrity_flags", "availability"} <= row.keys()


def test_candidate_detail_and_errors(client):
    assert client.get("/api/candidates/tiny/C1").json()["candidate_id"] == "C1"
    assert client.get("/api/candidates/tiny/NOPE").status_code == 404
    assert client.post("/api/rank", json={"jd_text": JD, "pool": "later"}).status_code == 503
    assert client.post("/api/rank", json={"jd_text": JD, "pool": "missing"}).status_code == 404
    assert client.post("/api/rank", json={"jd_text": "short", "pool": "tiny"}).status_code == 422
