# W1 usability review

Work plan story W1: *As a first-time user, I know what to do without reading the README.*

**Status (Nov 28):** expert review done and the top three problems fixed. **Still needed:** the hallway test below, with three people outside the team. Add what they trip on to the Findings table.

## Hallway test (to run)

Chosen over a single long session: three people, about five minutes each, on one laptop. It catches first-impression problems quickly; it won't catch issues deep in the flow, so watch the Results page closely.

**Before:** start the API and `npm run dev` with an API key set if you have one. Open http://localhost:5173 in a fresh private window. Have `frontend/e2e/fixtures/resume.docx` on the desktop and a real job posting copied to the clipboard.

**Say to each person (and nothing more):** "This app helps students improve a resume for a specific job. Here's a resume file and a job posting. Use the app to get feedback and download an improved version. Please think out loud. I can't help, but there are no wrong moves."

**Watch for and note:**
1. Do they find where to start without help?
2. Do they understand why Evaluate is disabled, and fix it?
3. Do they notice the progress bar and know roughly how long to wait?
4. On Results, can they say in their own words what the alignment grade means?
5. Do they find the per-bullet buttons, and change at least one bullet?
6. Do they find Download PDF, and the other formats behind the arrow?
7. Anything they say out loud that sounds confused ("what's…", "where do I…", "I guess…").

**Afterwards ask:** "What was the most confusing moment?" and "What would you change first?"

| Person | Major / year | Got to a download? | Time | Where they hesitated | What they said |
| --- | --- | --- | --- | --- | --- |
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |

Anything two of the three people trip on goes into Findings as High.

## How this review was done

Every page of the React app was walked through in a headless browser (`npm run e2e`) with screenshots at desktop and phone width, light and dark. Each screen was read as a first-time student with no README: what would they not understand, and what would they do next?

## Findings

| # | Page | What would confuse a first-time user | Severity | Status |
| --- | --- | --- | --- | --- |
| 1 | Loading, any server call | When the server is down, the page shows the browser's raw "Failed to fetch". Other failures show "Request failed (500)." Neither says what happened or what to do. | High | **Fixed:** "Couldn't reach the Resume Maxxer server. Check that it's running and try again." Server errors and rejected requests get plain sentences too. |
| 2 | Upload | "Evaluate resume" is greyed out with no reason. The job description hint only appears after you click away from the box. | High | **Fixed:** a line next to the button says what's missing ("To continue, add your resume and add 12 more characters to the job description."). |
| 3 | Nav, History, Results | Jargon a student wouldn't know: "Prompts" in the nav, a bare "-1" in History, "TF-IDF" on the Results page. | High | **Fixed:** nav says "Saved jobs", History says "Not graded (-1)", the Results card says "Not graded (score: -1)", and wording overlap is described as "How many words you share with the posting. A rough check; the alignment grade is the one to trust." |
| 4 | Results | "Rewritten bullets" offered no way to act on a bad rewrite. | Medium | **Fixed by W2:** use the rewrite, your original, or your own edit, per bullet. |
| 5 | Results | Fact warnings ("Check: 40+ isn't in your original") and the clarity score didn't explain themselves. | Medium | **Fixed by W3:** plain-language fact warnings and the clarity checks each bullet fails, with how to fix them. |
| 6 | Upload | After a page reload the job description and choices were gone. | Medium | **Fixed by W4.** |
| 7 | Header (phone) | "Resume Maxxer" wraps onto two lines next to four nav links. | Low | Open. |
| 8 | Loading | The step list advances on a timer, not on real progress, so it can sit on the last step for a while with a real key. | Low | Open. Real progress would need streaming from the API. |
| 9 | Results | Many buttons in the header (four) compete for attention; "Return to welcome page" is the most prominent but the least useful after reading results. | Low | Open. |
| 10 | Welcome | Doesn't say that history stays on this device or that resume text is sent to the model provider. | Low | Open; covered by W6. |
| 11 | Results | "Not graded" explains why, but not what to do (for example, "ask whoever runs the app to add an API key"). Only matters when the server has no key. | Low | Open. |
