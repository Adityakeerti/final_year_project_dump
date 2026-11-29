### Ablations (v2, tuned weights)

| system | jd | ndcg@10 | ndcg@50 | map@100 | p@10 | mrr | judged@10 |
|---|---|---|---|---|---|---|---|
| full | mean_dev | 0.933 | 0.766 | 0.445 | 0.850 | 1.000 | 1.000 |
| full | mean_test | 0.875 | 0.799 | 0.754 | 1.000 | 1.000 | 1.000 |
| - integrity | mean_dev | 0.933 | 0.766 | 0.445 | 0.850 | 1.000 | 1.000 |
| - integrity | mean_test | 0.775 | 0.754 | 0.705 | 0.950 | 0.750 | 1.000 |
| - requirement coverage | mean_dev | 0.753 | 0.578 | 0.268 | 0.650 | 1.000 | 0.800 |
| - requirement coverage | mean_test | 0.858 | 0.762 | 0.712 | 1.000 | 1.000 | 1.000 |
| - negative clauses | mean_dev | 0.910 | 0.723 | 0.392 | 0.850 | 1.000 | 0.950 |
| - negative clauses | mean_test | 0.840 | 0.800 | 0.759 | 1.000 | 1.000 | 1.000 |
| - bm25 | mean_dev | 0.918 | 0.718 | 0.404 | 0.850 | 1.000 | 1.000 |
| - bm25 | mean_test | 0.834 | 0.659 | 0.520 | 0.900 | 1.000 | 0.900 |
| - skill evidence | mean_dev | 0.914 | 0.733 | 0.422 | 0.900 | 1.000 | 1.000 |
| - skill evidence | mean_test | 0.881 | 0.765 | 0.704 | 1.000 | 1.000 | 1.000 |
| - experience fit | mean_dev | 0.848 | 0.711 | 0.371 | 0.700 | 1.000 | 0.900 |
| - experience fit | mean_test | 0.875 | 0.787 | 0.742 | 1.000 | 1.000 | 1.000 |
| - constraints | mean_dev | 0.410 | 0.335 | 0.095 | 0.400 | 0.417 | 0.750 |
| - constraints | mean_test | 0.487 | 0.625 | 0.492 | 0.600 | 0.333 | 0.850 |