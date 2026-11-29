### Integrity validation (synthetic corruption of 500 clean profiles per setting)

Flag rate on the unmodified 100K pool: 74 / 100000 = 0.074% (dataset README states ~80 planted honeypots).

| Anomaly | Strength | Detected | Recall |
|---|---|---|---|
| yoe_inflation | 2 | 0/500 | 0.0% |
| yoe_inflation | 3 | 500/500 | 100.0% |
| yoe_inflation | 4 | 500/500 | 100.0% |
| yoe_inflation | 6 | 500/500 | 100.0% |
| duration_mismatch | 4 | 0/500 | 0.0% |
| duration_mismatch | 8 | 500/500 | 100.0% |
| duration_mismatch | 12 | 500/500 | 100.0% |
| duration_mismatch | 24 | 500/500 | 100.0% |
| zero_month_expert | 2 | 0/500 | 0.0% |
| zero_month_expert | 3 | 500/500 | 100.0% |
| zero_month_expert | 5 | 500/500 | 100.0% |
| assessment_contradiction | 2 | 26/500 | 5.2% |
| assessment_contradiction | 3 | 500/500 | 100.0% |
| assessment_contradiction | 5 | 500/500 | 100.0% |
| impossible_dates | 30 | 500/500 | 100.0% |
| impossible_dates | 365 | 500/500 | 100.0% |