# B2' baseline (test split, 1,010 pairs)

Base-paper judge design (App. A.2 prompt, reference + translation, only pairs flagged by the released heuristic), re-run with Gemini 3.6 Flash.
Added after the RQ1/RQ2 results were known. First complete run. 811 pairs judged, 0 failed; 199 unflagged pairs count as "no bias". Total cost about $2.43.

Pooled over six categories (main comparison, fixed before the run):

| System | P | R | F1 | FP |
|---|---|---|---|---|
| B2 released judge (2.5 Flash) | .259 | .730 | .383 | 494 |
| B2' base design, 3.6 Flash | .262 | .595 | .364 | 397 |
| E1 our judge, no evidence | .369 | .468 | .413 | 190 |
| E2 our judge + evidence | .411 | .536 | .465 | 182 |

- E2 vs B2': +0.101 (95% CI 0.055 to 0.141): interval excludes zero.
- E1 vs B2': +0.049 (-0.007 to 0.097): not clear.
- Any-bias F1: B2' .601, E2 .611: no clear difference.
- Per category, E2 vs B2': cultural +0.126 and religious +0.175 (intervals exclude zero; religious has 18 positives); gender +0.001 (no difference); sociocultural -0.072 and racial -0.400 (B2' higher, intervals reach or include zero); social 0 for both.
- E2 and B2' differ in prompt, source text, output format, pairs read and evidence, so this is a comparison of whole designs. The effect of evidence alone is E2 vs E1.
- Repeat check: 53 of 60 pairs (88.3%) got the same labels (E1 98.3%, E2 95.0% in RQ1).

Post-hoc check (made after seeing the results, explanation only): 488 of the 494 B2 false positives lie inside the categories the heuristic flagged for that pair, against 139 of 397 for B2'. If labels outside the flagged categories are dropped for every system, pooled F1 is B2 .385, B2' .534, E1 .516, E2 .582; E2 vs B2' is +0.048 (95% CI -0.002 to 0.095), so not clear in this view.
