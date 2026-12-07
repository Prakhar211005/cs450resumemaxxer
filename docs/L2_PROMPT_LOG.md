# L2: rewrites that add claims the student did not make

Owner: Prakhar Sahu (LLM and truthfulness). Written Dec 6, 2026.

**Status: fix written, not yet measured with the real model.** The prompt change below is in `resume_maxxer/llm.py` (`BULLET_RULES`). Whether it works is decided by a real-key run: `measure_factcheck --judge` (L4) and a repeat of E2 (about $0.80). Until then, do not report the added-claims rate as fixed.

## What was wrong

The E2 run (Nov 28, `claude-opus-5-5`) rewrote 113 bullets. A first read, done by Claude Code and not by a person, found roughly a quarter added a purpose, outcome, audience or stronger verb that the student's facts did not state. The rule-based guard in `factcheck.py` only sees numbers and named terms, so it scored factual accuracy 1.000 anyway.

## Invented details logged so far

These are the five examples in `evaluation/e2/README.md`. Add a row for each new one found when the 113 bullets and the 20-case drafts are read by a person.

| Case | Student's fact | What the rewrite added | Kind |
| --- | --- | --- | --- |
| example_15 | explained rules clearly | "...making sure each activity's structure and expectations were understood before play began" | Added outcome |
| example_20 | trained two new employees | "...on store procedures and daily responsibilities" | Added scope, likely from the posting |
| example_11 | summarized missing responses for the research lead | "...to support reporting needs" | Added purpose, from the posting |
| example_08 | asked staff about recurring problems | "Interviewed staff..." | Verb claims more than the fact |
| example_17 | presented two recommendations | "Presented two data-informed recommendations to improve the email campaign" | Added basis and purpose |

The L1 smoke test showed the same thing: "organized circulation records" became "...maintaining orderly data for day-to-day reference".

## Likely cause

The old last rule said: "When a target job is given, lead with what is most relevant to it and use its wording only where the input supports it." That rule invites the model to borrow the posting's goals ("support reporting", "improve the campaign") and to read "supports" loosely. Nothing told it that a purpose clause counts as a new fact.

## Prompt change (`BULLET_RULES`, used by `draft_bullets` and `revise_bullets`)

- **Removed** the "use its wording" rule.
- **Added** a rule that bans adding a purpose, reason, result, audience or scope the input does not state, with the trailing-clause patterns named ("to support ...", "to improve ...", "ensuring ...", "making sure ...", "resulting in ..."), and bans verbs that claim more ("asked" to "interviewed", "helped" to "led").
- **Added** a rule that the target job only decides order and which of the input's own words to prefer, and is never a source of facts.
- **Added** a fallback: if a bullet cannot be clearer without adding something, keep it close to the input.

`SYSTEM_PROMPT` is unchanged on purpose: it is part of every stand-in request key, so changing it would orphan all 82 recorded stand-in replies, not only the bullet ones.

## Side effect handled

Stand-in replies are keyed by a hash of the prompt, so the new `BULLET_RULES` changed the key of all 39 recorded bullet replies (37 drafts for the 20 cases, 2 for the demo resume). They were re-keyed in `evaluation/standin/replies.json` and the two files under `evaluation/standin/authoring/`. The reply text is unchanged. Re-running `python -m evaluation.run_eval` in stand-in mode gives the same metrics as the saved `results_standin.csv`. These replies were written by Claude Code under the old prompt, so they say nothing about the new prompt; they only keep the stand-in pipeline and the demo rehearsal working.

## What is left for L2 to be done

1. Someone reads the 113 E2 bullets and the drafts and adds every invented detail to the table above (the story asks for a human read).
2. With a key: `python -m evaluation.measure_factcheck --judge` (L4), then `python -m evaluation.run_eval` again, then a read of the new rewrites. Compare the share of bullets that add a claim with the roughly one in four from E2.
3. If claims still appear, tighten the rules again and log what changed here.
