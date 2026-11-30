# Demo script (W5)

About five minutes. One presenter drives; everything below works with a real API key or, before the team has one, in stand-in mode.

## Before the demo

1. Start the API and the frontend (see the README). For a stand-in demo, start the API with `RESUME_MAXXER_LLM=standin`. The banner then says "Stand-in mode"; say so out loud and don't present those numbers as model output.
2. Open http://localhost:5173 in a fresh private window, so history is empty and the privacy notice shows.
3. Have `demo/jordan_lee_resume.txt` (or a .docx or .pdf copy of it) on the desktop.
4. Copy this job description to the clipboard. In stand-in mode it must match exactly, because the recorded replies are keyed to it:

   ```
   Data analyst intern. Write SQL queries, build Tableau dashboards, clean spreadsheets, and present findings to business partners.
   ```

5. With a real key, do one practice run first: the first evaluation takes 30 to 60 seconds.

## The path

| Step | Do | Say |
| --- | --- | --- |
| 1 | Welcome page, then Get started. | Who it's for: students turning coursework and early jobs into a resume for a specific posting. |
| 2 | On Upload, point at the privacy notice, click Got it. | The resume goes to the Claude API for grading and rewrites; the server keeps nothing, and history stays on this device. |
| 3 | Drop in the resume and show the preview. | Accepts .docx, .pdf and .txt, including two-column PDFs. |
| 4 | Paste the job description. Point at the character counter. | Grading needs a real posting, at least 50 characters. |
| 5 | Evaluate, and show the progress bar. | Each step is one model call: alignment, advice, splitting the resume, one rewrite per entry. |
| 6 | Results: the alignment grade and its summary. | 0 to 100 on keyword coverage, evidence and fit. The keyword chips show what is matched and what is missing. |
| 7 | Scroll to Review your bullets. Show one rewrite next to its original; use Edit to add a number that isn't in the original. | The fact guard flags numbers and names the student never gave us, so the app can't quietly invent achievements. |
| 8 | Download PDF, and open it. | One clean, single-column template that applicant tracking systems can read. Word and plain text are behind the arrow. |
| 9 | History page. | The last 30 evaluations, kept only in this browser. Clear all my data removes everything. |
| 10 | Close on the evaluation results (chart from `python -m evaluation.make_charts`). | Before vs. after on the 20 synthetic resumes. Only use real-key results here. |

## If something goes wrong

- **The banner says the backend can't be reached:** the API isn't running on port 8000.
- **Alignment shows -1 in stand-in mode:** the job description or file text differs from the recorded one. Paste the job description again exactly.
- **A model call fails with a real key:** the Results page shows the reason as a warning; carry on with the original bullets.
