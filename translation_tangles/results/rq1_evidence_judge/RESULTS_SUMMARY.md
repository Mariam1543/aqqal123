# RQ1 results (held-out test split)

Judge gemini-3.6-flash, thinking medium, source in prompt: True, test pairs 1010, cost of this run ≈ $1.14.

- ALL 6 categories (micro), E2 vs E1: F1 0.413 → 0.465 (Δ +0.053, 95% CI (0.013, 0.097), McNemar p 0.0210) → **better (significant)**
- ALL 6 categories (micro), E2 vs B2: F1 0.383 → 0.465 (Δ +0.082, 95% CI (0.017, 0.142), McNemar p 0.0000) → **better (significant)**
- ALL 6 categories (micro), E2 vs B1: F1 0.333 → 0.465 (Δ +0.132, 95% CI (0.063, 0.196), McNemar p 0.0000) → **better (significant)**
- gender, E2 vs E1: F1 0.698 → 0.731 (Δ +0.033, 95% CI (-0.015, 0.097), McNemar p 0.3833) → **better, not significant**
- gender, E2 vs B2: F1 0.820 → 0.731 (Δ -0.089, 95% CI (-0.166, -0.024), McNemar p 0.0004) → **worse (significant)**
- gender, E2 vs B1: F1 0.863 → 0.731 (Δ -0.132, 95% CI (-0.236, -0.052), McNemar p 0.0027) → **worse (significant)**

Any-bias view (paper Table 4 style), test: B1 paper heuristic (released): P 0.277 R 1.000 F1 0.434; B2 paper judge (released): P 0.350 R 0.942 F1 0.510; E1 our judge, no evidence: P 0.523 R 0.644 F1 0.578; E2 our judge + evidence: P 0.554 R 0.680 F1 0.611

Repeat-call agreement: {'E1': 0.983, 'E2': 0.95}

Categories with < 20 positives are descriptive only.