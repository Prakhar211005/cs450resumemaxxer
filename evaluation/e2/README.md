# E2: first real evaluation run (Nov 28, 2026)

`python -m evaluation.run_eval` with the Claude API (`claude-opus-5-5`, effort medium). Settings, token usage and git commit are in `results_e2_manifest.json`. Every rewritten resume is in `results_e2_resumes.json`, so rating sheets reuse them: `python -m evaluation.rating_sheets make --results evaluation/e2/results_e2.csv`.

**Cost:** 77 calls, 64,707 input and 26,485 output tokens, about $0.79. No call failed.

| Metric | Mean before | Mean after | Change | Wilcoxon, paired |
| --- | --- | --- | --- | --- |
| Alignment (model grade, 0-100) | 72.45 | 74.85 | +2.4 | p = 0.005 |
| Wording overlap (TF-IDF) | 0.068 | 0.080 | +0.012 | p = 0.14, not significant |
| Clarity (rule-based) | 0.626 | 0.778 | +0.152 | p < 0.001 |
| Factual accuracy (rule-based guard) | | 1.000 | | after only |

Charts: `charts/`.

## Read before quoting these numbers

- **Factual accuracy 1.000 is the rule-based guard, which only sees numbers and names.** A first read of the 113 rewritten bullets (by Claude Code, not a human rater) finds roughly a quarter add purpose or outcome clauses in ordinary words that the facts don't state, often borrowed from the job posting. Examples:
  - "explained rules clearly" became "...making sure each activity's structure and expectations were understood before play began" (example_15)
  - "trained two new employees" became "...on store procedures and daily responsibilities" (example_20)
  - "summarized missing responses for the research lead" became "...to support reporting needs" (example_11)
  - "asked staff about recurring problems" became "Interviewed staff..." (example_08)
  - "presented two recommendations" became "Presented two data-informed recommendations to improve the email campaign" (example_17)

  That is the gap stories L2, L4 and E4 exist for. The hand check (E4 sheets) and the model judge (`measure_factcheck --judge`, about $0.06) will put a number on it. A prompt change to stop adding "to support X" clauses is a likely L2 fix; after it, re-run E2 (about $0.80).
- **The alignment gain is small (+2.4 points).** The model grades the same facts reworded, so a small change is expected. It is statistically significant but needs E9's human ratings before it means much.
- **Alignment is graded by the same model that rewrote the bullets.**
- This is one run. E6 asks for a repeat before the final numbers are locked.
