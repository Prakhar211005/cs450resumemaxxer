# Data

Nothing in `job_postings/` or `resumes/` is committed (see `.gitignore`). Each person fetches the data locally; share large sets through the team drive, not git.

## `job_postings/`: training corpus for job matching

One posting per `.txt` file, plain text, any file name. Aim for at least 100 entry-level and internship postings across the majors we target.

Fetch (needs a free key from https://developer.usajobs.gov/apirequest/; set `USAJOBS_API_KEY` and `USAJOBS_EMAIL` first):

```
python -m resume_maxxer.fetch_postings --target 100
```

This writes one `.txt` per posting plus `_manifest.json` (date, counts, terms link). Federal postings are more formal than private-sector internships, so say so in the report.

Train with:

```
python -m resume_maxxer.train
```

This writes `models/tfidf.joblib`. The app and the evaluation script use it automatically when it exists, and fall back to untrained scoring when it does not. Training needs at least 20 postings.

## `resumes/`: real resumes for calibration

Optional. Use only resumes whose owners agreed, and remove names, emails, phone numbers, and addresses before saving them. They are for checking the parser and calibrating the score bands in `similarity.py`, not for the 20-resume test plan, which uses the synthetic cases in `evaluation/synthetic/`.

## Before adding a data source

Write down where it came from and its license or terms of use in this file, so the final report can cite it.

| Source | What | Added by | Terms |
| --- | --- | --- | --- |
| USAJOBS Search API (`data.usajobs.gov`), hiring paths `student` and `graduates` | Federal student and recent-graduate job announcements, as plain text | _Add your name and the date when you run it_ | OPM "Public Data": copying, storing, analyzing and redistributing are allowed; attribution to USAJOBS is encouraged; do not present it as official. https://developer.usajobs.gov/guides/terms-of-service |

## Hand-labeled resumes for parser scoring (T1)

Put each test resume in `resumes/` with an answer file next to it: `name.docx` and `name.expected.json`, shaped like `Resume.to_dict()` with each entry's bullets under `facts`. Write the answer from the visible resume, not from the parser's output. Then run `python -m evaluation.score_parser`. Use real templates (Word, Google Docs, Overleaf) with made-up content.
