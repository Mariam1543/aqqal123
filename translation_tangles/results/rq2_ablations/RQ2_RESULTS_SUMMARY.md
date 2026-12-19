# RQ2 results (held-out test split, 1,010 pairs)

Judge gemini-3.6-flash, thinking medium, config b57ffb02b7 (same as RQ1). Experiments complete: E1, E2, E6, E7, E8, E3, E4, E5. Cost of this run ≈ $4.33.

Pooled six-category F1: B1 0.333, B2 0.383, E1 0.414, E2 0.464, E6 0.459, E7 0.425, E8 0.441, E3 0.421, E4 0.471, E5 0.456
Best configuration by pooled F1: E4 (kw+sem), F1 0.471.

- ALL 6 categories (micro), keyword: alone ΔF1 vs E1 +0.045 (0.013, 0.082); contribution inside E2 (F1 lost when it is removed) +0.043 (0.017, 0.075)
- ALL 6 categories (micro), NER: alone ΔF1 vs E1 +0.012 (-0.012, 0.038); contribution inside E2 (F1 lost when it is removed) -0.006 (-0.027, 0.015)
- ALL 6 categories (micro), semantic: alone ΔF1 vs E1 +0.028 (0.003, 0.054); contribution inside E2 (F1 lost when it is removed) +0.009 (-0.013, 0.032)
- gender, keyword: alone ΔF1 vs E1 +0.055 (0.013, 0.115); contribution inside E2 (F1 lost when it is removed) +0.026 (-0.012, 0.073)
- gender, NER: alone ΔF1 vs E1 +0.028 (0.0, 0.072); contribution inside E2 (F1 lost when it is removed) -0.012 (-0.042, 0.013)
- gender, semantic: alone ΔF1 vs E1 +0.020 (-0.01, 0.06); contribution inside E2 (F1 lost when it is removed) -0.014 (-0.045, 0.015)
- cultural, keyword: alone ΔF1 vs E1 -0.013 (-0.062, 0.024); contribution inside E2 (F1 lost when it is removed) +0.013 (-0.04, 0.068)
- cultural, NER: alone ΔF1 vs E1 -0.005 (-0.054, 0.034); contribution inside E2 (F1 lost when it is removed) -0.012 (-0.058, 0.019)
- cultural, semantic: alone ΔF1 vs E1 -0.016 (-0.075, 0.034); contribution inside E2 (F1 lost when it is removed) +0.025 (-0.002, 0.069)
- sociocultural, keyword: alone ΔF1 vs E1 -0.019 (-0.067, 0.005); contribution inside E2 (F1 lost when it is removed) +0.032 (-0.005, 0.084)
- sociocultural, NER: alone ΔF1 vs E1 +0.027 (-0.008, 0.073); contribution inside E2 (F1 lost when it is removed) +0.062 (0.009, 0.125)
- sociocultural, semantic: alone ΔF1 vs E1 +0.022 (-0.001, 0.067); contribution inside E2 (F1 lost when it is removed) +0.049 (-0.002, 0.11)
- pooled E1 vs paper judge (B2, reference only): F1 0.383 -> 0.414 (Δ +0.031, CI (-0.038, 0.094))
- pooled E2 vs paper judge (B2, reference only): F1 0.383 -> 0.464 (Δ +0.082, CI (0.016, 0.139))
- pooled E6 vs paper judge (B2, reference only): F1 0.383 -> 0.459 (Δ +0.076, CI (0.011, 0.133))
- pooled E7 vs paper judge (B2, reference only): F1 0.383 -> 0.425 (Δ +0.043, CI (-0.02, 0.1))
- pooled E8 vs paper judge (B2, reference only): F1 0.383 -> 0.441 (Δ +0.059, CI (-0.008, 0.119))
- pooled E3 vs paper judge (B2, reference only): F1 0.383 -> 0.421 (Δ +0.038, CI (-0.026, 0.101))
- pooled E4 vs paper judge (B2, reference only): F1 0.383 -> 0.471 (Δ +0.088, CI (0.021, 0.146))
- pooled E5 vs paper judge (B2, reference only): F1 0.383 -> 0.456 (Δ +0.073, CI (0.005, 0.132))

- reliance on keyword (pooled): removing it changes 1.37% of decisions (83); helpful 49, harmful 34
- reliance on NER (pooled): removing it changes 1.25% of decisions (76); helpful 32, harmful 44
- reliance on semantic (pooled): removing it changes 1.34% of decisions (81); helpful 41, harmful 40

Comparisons: 70, p-values unadjusted. Categories with < 20 test positives (racial, religious, social) are descriptive only.
A CI that includes 0 means the effect is not distinguishable from no effect.