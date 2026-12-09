### Efficiency (v2, synthetic 100K pool, CPU only)

- Machine: x86_64, 16 logical CPUs, Python 3.14.10
- Load 100K candidates (pickle cache): 2.1 s
- Engine build with warm embedding cache (8,922 unique chunks): 14.8 s (cold build incl. embedding all chunks was measured at ~219 s on 26 Nov while other jobs shared the CPU)
- Rank 100K + explain top-100 per JD: JD1 2.4 s, JD2 2.3 s, JD3 2.3 s, JD4 2.3 s
- Peak RAM (whole process): 3,424 MB