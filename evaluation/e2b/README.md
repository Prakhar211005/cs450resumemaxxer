# E2b: re-run after the L2 prompt fix (Dec 6, 2026)

`python -m evaluation.run_eval --out evaluation/e2b/results_e2b.csv` with the Claude API (`claude-opus-5-5`, effort medium), on the code in commit 8b5c802 (the L2 fix and the L5, L6, L7 tools merged). Settings, token usage and prompt hashes are in `results_e2b_manifest.json`; every rewritten resume is in `results_e2b_resumes.json`. 77 calls, 72,691 input and 28,977 output tokens, no failures. The run did not print a dollar cost because the price variables were unset; about $0.87 scaled from E2.

| Metric | Mean before | Mean after | Change | E2 change |
| --- | --- | --- | --- | --- |
| Alignment (model grade, 0-100) | 73.30 | 71.95 | -1.35 | +2.4 |
| Wording overlap (TF-IDF) | 0.068 | 0.067 | -0.001 | +0.012 |
| Clarity (rule-based) | 0.626 | 0.669 | +0.043 | +0.152 |
| Factual accuracy (rule-based guard) | | 1.000 | | 1.000 |

No significance tests were run on this table.

## Read before quoting these numbers

- **One run, and the grader is noisy.** The unchanged "before" resumes graded 73.30 here and 72.45 in E2. In `example_14` the rewritten bullets equal the originals word for word and the grade still moved from 66 to 64. Differences of a point or two in alignment are not results; L7 measures the noise.
- **The rule-based factual accuracy of 1.000 still says nothing about plain-word claims.** The claims check is a hand read, in `docs/L2_PROMPT_LOG.md`: no clear invented claim in 111 bullets, 3 borderline. That read was done by Claude Code, not a person.
- **The rewrites changed much less than in E2:** 78% of new bullets are within 80% similarity of an original fact, against 15% in E2. That is the likely reason clarity improved less and alignment did not improve.
- Model judge on the labeled set (`measure_factcheck --judge`): 20 of 20 planted claims caught, no false alarms. The labels were made for the test, so treat it as a minimum check.
