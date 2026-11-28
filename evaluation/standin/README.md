# Stand-in model replies

Used only when `RESUME_MAXXER_LLM=standin`. Each request the app would send to the Claude API is keyed by a hash of its system prompt, prompt and output schema (`resume_maxxer/standin.py`). If `replies.json` has that key, the recorded reply comes back. Otherwise the request is saved to `pending.json` (git-ignored), and the call fails the same way a real failed call does: alignment is -1 and bullets keep their original wording.

## What is recorded here

82 replies, written on Nov 28 by Claude Code acting as the model, before the team had an API key:

| Set | Replies | Source file |
| --- | --- | --- |
| Bullet drafts for the 20 synthetic cases (`run_eval`) | 37 | `authoring/drafts_round1.json` |
| Alignment grades, before and after, for the 20 cases | 40 | `authoring/make_alignment.py` |
| The demo resume (`demo/jordan_lee_resume.txt` with the job description in `docs/DEMO_SCRIPT.md`): alignment, advice, structure, two rewrites | 5 | `authoring/demo_jordan_lee.json` |

`results_standin.csv` and `charts/` are the stand-in evaluation run made from them.

## What these results are not

They are **not Claude API results**. Different author, no sampling, and the author could see the test cases and the fact-check labels. Use them to check that the pipeline, charts and app work, never as numbers in the report. The real E2 run replaces them.

Any change to a prompt in `llm.py` changes the request keys, so the affected replies stop matching and show up as pending again.

## Adding replies

```
RESUME_MAXXER_LLM=standin python -m evaluation.run_eval     # or use the app
python -m resume_maxxer.standin pending                     # what still needs a reply
python -m resume_maxxer.standin add <key> reply.txt         # one reply (raw text or JSON text)
python -m resume_maxxer.standin import replies.json         # many: {key: reply}; a list becomes {"bullets": [...]}
```

Write each reply the way the model is told to in the prompt: same JSON shape, only the facts given.
