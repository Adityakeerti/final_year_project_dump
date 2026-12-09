"""Human review app for the annotation queue (docs/final_plan.md §6.3).

  streamlit run benchmark/labeling/review_app.py

- "audit" items are BLIND: the reviewer sees only the JD and the candidate card.
- "adjudicate" items show both LLM labels (grade, rationale, quotes) AFTER the reviewer
  opens the expander — decide from the card, use the LLM notes only as hints.
Saves to labeling/review/human_labels.csv (jd, candidate_id, grade, integrity_concern, reviewer, note, ts).
Each reviewer can filter to their own share (items are split by index modulo team size).
"""

from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent))

from hiresense.data import synthetic_pool  # noqa: E402
from benchmark.labeling.cards import card  # noqa: E402
from benchmark.labeling.merge import A_NAME, B_NAME, HUMAN, REVIEW, load  # noqa: E402

JDS_DIR = ROOT / "labeling" / "jds"
RUBRIC = ROOT / "labeling" / "rubrics" / "rubric.md"
TEAM = ["Adityakeerti", "Megha", "Aakash", "Arpan"]

st.set_page_config(page_title="Hire Sense label review", layout="wide")


@st.cache_resource
def pool():
    return {c.candidate_id: c for c in synthetic_pool()}


@st.cache_data
def jd_text(jd):
    return next(JDS_DIR.glob(f"{jd}_*.md")).read_text()


def done_keys():
    if not HUMAN.exists():
        return set()
    return {(r["jd"], r["candidate_id"]) for r in csv.DictReader(open(HUMAN))}


queue = list(csv.DictReader(open(REVIEW / "queue.csv")))
reviewer = st.sidebar.selectbox("Reviewer", TEAM)
mine = [q for i, q in enumerate(queue) if i % len(TEAM) == TEAM.index(reviewer)]
done = done_keys()
todo = [q for q in mine if (q["jd"], q["candidate_id"]) not in done]
st.sidebar.metric("Your items left", f"{len(todo)} / {len(mine)}")
with st.sidebar.expander("Rubric"):
    st.markdown(RUBRIC.read_text())

if not todo:
    st.success("All your items are reviewed. Thank you!")
    st.stop()

q = todo[0]
jd, cid = q["jd"], q["candidate_id"]
left, right = st.columns([1, 1])
with left:
    st.subheader(f"{jd} — job description")
    st.text_area("JD", jd_text(jd), height=600, label_visibility="collapsed")
with right:
    st.subheader(f"Candidate {cid}  ·  mode: {q['mode']}")
    st.text_area("Card", card(pool()[cid]), height=600, label_visibility="collapsed")

if q["mode"] == "adjudicate":
    with st.expander("Show LLM labels (decide from the card; these are hints)"):
        for name in (A_NAME, B_NAME):
            r = load(name, jd).get(cid, {})
            st.markdown(f"**{name}** — grade **{r.get('grade')}**, integrity concern: {r.get('integrity_concern')}, "
                        f"quotes verified: {r.get('evidence_ok')}")
            st.write(r.get("rationale", r.get("error", "")))
            for qt in r.get("evidence_quotes", []) or []:
                st.caption(f"“{qt}”")

with st.form(key=f"{jd}-{cid}"):
    grade = st.radio("Grade", [0, 1, 2, 3, 4], horizontal=True, index=None,
                     captions=["not relevant / impossible", "weak", "partial", "good", "excellent"])
    integ = st.checkbox("Integrity concern (impossible / fraudulent profile)")
    note = st.text_input("Note (optional)")
    if st.form_submit_button("Save & next", type="primary"):
        if grade is None:
            st.error("Pick a grade.")
        else:
            new = not HUMAN.exists()
            with open(HUMAN, "a", newline="") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["jd", "candidate_id", "grade", "integrity_concern", "reviewer", "note", "ts"])
                w.writerow([jd, cid, grade, int(integ), reviewer, note, int(time.time())])
            st.rerun()
