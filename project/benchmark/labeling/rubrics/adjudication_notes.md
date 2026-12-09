# Adjudication notes (written 2026-11-26, before adjudication; clarifies the frozen rubric, does not change it)

The two LLM annotators mostly disagreed on *soft* constraints. To make adjudication consistent, these readings of
the rubric's rule 5 ("notice period beyond the JD's stated tolerance → one grade lower") and of the grade-3
definition ("location needs relocation" = one gap) are fixed for every JD.

## Notice-period tolerance per JD (from each JD's own wording)
| JD | JD wording | Tolerance used | One grade lower if notice is |
|---|---|---|---|
| JD1 | "love sub-30-day notice. We can buy out up to 30 days. 30+ day notice candidates are still in scope but the bar gets higher" | 60 days (30 + 30 buyout) | > 60 days |
| JD2 | "up to 60 days is fine; longer considered case by case" | 60 days | > 60 days |
| JD3 | "we prefer 30 days or less" | 30 days | > 30 days |
| JD4 | "up to 45 days preferred" | 45 days | > 45 days |

## Location
- Candidate already in (or adjacent to) a JD city, or the JD allows remote in that country → no gap.
- In India, outside the JD cities, **willing** to relocate → no gap.
- In India, outside the JD cities, **not willing** to relocate, JD is onsite/hybrid → **one gap** (so not grade 4).
- Outside India and not willing to relocate → at most grade 2 (rubric rule 5).
- Outside India but willing to relocate → one gap.

## Gaps and order of operations
1. Integrity first (impossible card → 0).
2. Base grade from the JD anchor that matches the described work.
3. One-grade reductions (notice beyond tolerance; experience > 2 years outside range, or one grade for flexible-range JD1).
   A single location gap only blocks grade 4 (a 4 becomes 3); it is not an extra reduction for grades ≤ 3.
4. Caps ("at most N") last; caps are maximums, never targets.

## Integrity — what counts as "internally impossible"
- Flag: claimed years exceed the dated career by ≥ 3 years; a job's stated months contradict its own dates by > 6;
  ≥ 3 expert/advanced skills with 0 months; ≥ 3 expert/advanced skills with assessment < 35.
- Do **not** flag on their own: a single low-assessment skill, skill durations longer than the career (common
  generator noise in this dataset), odd education dates.
