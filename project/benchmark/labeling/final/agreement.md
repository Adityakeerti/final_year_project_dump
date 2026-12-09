# Annotation agreement report

Labels: Annotator A = Claude Opus 5.5 agents, Annotator B = Claude Sonnet 5.5 agents, adjudicator = independent Claude Opus 5.5 agents (team could not do human review; LLM-only labels, disclosed). Final = human > adjudicator > min(A, B).

## JD1
- items with both LLM labels: 184
- κw(A, B) = 0.920; exact agreement 73.37%
- blind audit (25 agreed items re-graded by the adjudicator without seeing A/B): κw(adjudicator, A/B consensus) = 0.565; exact 76%; within 1 grade 92%
- disagreements resolved by adjudicator: 11
- final grade distribution: {0: 83, 1: 39, 2: 14, 3: 32, 4: 16}

## JD2
- items with both LLM labels: 200
- κw(A, B) = 0.853; exact agreement 72.00%
- blind audit (25 agreed items re-graded by the adjudicator without seeing A/B): κw(adjudicator, A/B consensus) = 0.959; exact 84%; within 1 grade 100%
- disagreements resolved by adjudicator: 34
- final grade distribution: {0: 20, 1: 27, 2: 63, 3: 63, 4: 27}

## JD3
- items with both LLM labels: 191
- κw(A, B) = 0.816; exact agreement 83.77%
- blind audit (25 agreed items re-graded by the adjudicator without seeing A/B): κw(adjudicator, A/B consensus) = 0.762; exact 72%; within 1 grade 100%
- disagreements resolved by adjudicator: 10
- final grade distribution: {0: 23, 1: 86, 2: 47, 3: 35}

## JD4
- items with both LLM labels: 169
- κw(A, B) = 0.798; exact agreement 60.95%
- blind audit (25 agreed items re-graded by the adjudicator without seeing A/B): κw(adjudicator, A/B consensus) = 0.952; exact 88%; within 1 grade 100%
- disagreements resolved by adjudicator: 36
- final grade distribution: {0: 31, 1: 39, 2: 62, 3: 33, 4: 4}
