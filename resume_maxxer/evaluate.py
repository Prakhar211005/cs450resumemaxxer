"""One-call evaluation of a draft resume, used by the HTTP API.

Steps: model-graded job alignment (llm.score_alignment, -1 when it cannot
grade), TF-IDF wording overlap, writing advice, parse into sections, rewrite
bullets, fact-check the rewrites, score clarity before and after.
LLM failures never abort the run; the step falls back and a warning is added.
"""

from __future__ import annotations

from collections.abc import Callable
from itertools import zip_longest

from resume_maxxer import factcheck, llm, metrics, parser, pdf_export, similarity
from resume_maxxer.models import Resume


ProgressCallback = Callable[[int, int, str], None]


def evaluate(
    resume_text: str, job_description: str = "", on_progress: ProgressCallback | None = None
) -> tuple[dict, Resume]:
    """Return (evaluation dict for the frontend, revised Resume for DOCX export).

    `on_progress(done, total, label)` is called before each step with how many
    steps are finished and what starts now; the API streams these to the
    Loading page. `total` grows once the resume is split into entries, since
    each entry is one rewrite call.

    Raises ValueError if there is no resume text, or the job description is
    shorter than llm.MIN_JOB_DESCRIPTION_CHARS.
    """
    with llm.track_usage() as usage:
        evaluation, resume = _evaluate(resume_text, job_description, on_progress)
    evaluation["usage"] = {**usage, "estimatedCostUsd": llm.estimate_cost(usage)}
    return evaluation, resume


def _evaluate(
    resume_text: str, job_description: str, on_progress: ProgressCallback | None
) -> tuple[dict, Resume]:
    progress = {"done": 0, "total": 5}  # alignment, advice, parse, >=1 rewrite, scoring

    def step(label: str) -> None:
        if on_progress:
            on_progress(progress["done"], progress["total"], label)
        progress["done"] += 1

    if not resume_text.strip():
        raise ValueError("No text found in this file.")
    if problem := llm.job_description_problem(job_description):
        raise ValueError(problem)

    warnings: list[str] = []

    def safe(function, *args, fallback):
        try:
            return function(*args)
        except llm.LLMError as error:
            if str(error) not in warnings:
                warnings.append(str(error))
            return fallback

    step("Grading alignment with the job")
    alignment = llm.score_alignment(resume_text, job_description)
    wording = similarity.match_score(resume_text, job_description)
    if alignment["score"] == llm.UNSCORABLE:
        # M5: the model couldn't grade, so the missing keywords come from wording overlap.
        alignment["missingKeywords"] = similarity.missing_keywords(resume_text, job_description)
        alignment["missingKeywordsSource"] = "wording"
    else:
        alignment["missingKeywordsSource"] = "model"

    step("Writing advice")
    advice = safe(llm.advise, resume_text, job_description, fallback="")

    step("Splitting your resume into sections")
    resume = parser.parse_resume(resume_text)
    progress["total"] = 4 + len(resume.experience) + len(resume.projects)
    clarity_before = metrics.resume_clarity(_with_original_bullets(resume))

    entries = []
    for section, items in (("Experience", resume.experience), ("Projects", resume.projects)):
        for entry in items:
            step(f"Rewriting {', '.join(p for p in (entry.title, entry.organization) if p) or 'an entry'}")
            entry.bullets = safe(
                llm.revise_bullets, entry.facts, job_description, fallback=list(entry.facts)
            )
            context = f"{entry.title} {entry.organization}"
            pairs = zip_longest(entry.facts, entry.bullets, fillvalue="")
            entries.append(
                {
                    "section": section,
                    "title": ", ".join(p for p in (entry.title, entry.organization) if p)
                    or "Untitled entry",
                    # Sent back with /api/check-bullet and /api/regenerate-bullet when
                    # the student edits or regenerates one bullet on the Results page.
                    "facts": list(entry.facts),
                    "context": context,
                    "bullets": [
                        {
                            "original": original,
                            "revised": revised,
                            **check_bullet(revised, entry.facts, context),
                            "originalIssues": metrics.bullet_issues(original) if original else [],
                        }
                        for original, revised in pairs
                    ],
                }
            )

    step("Scoring clarity")
    if not entries:
        warnings.append(
            "No experience or project sections were found, so there were no bullets to "
            "rewrite. Check that your resume uses standard section headings."
        )
    if not llm.is_configured():
        warnings.append("No Anthropic API key is set, so bullets were not rewritten.")
    if llm.provider() == "standin":
        warnings.append(
            "Stand-in mode: model replies were written ahead of time, not by the Claude API. "
            "Treat these results as a test of the app, not as real model output."
        )
    pages = pdf_export.page_count(resume)
    if pages > 1:
        warnings.append(
            f"Your resume runs to {pages} pages in this template. Most student resumes "
            "should fit on one page: cut older or less relevant bullets."
        )

    evaluation = {
        "alignment": alignment,
        # TF-IDF overlap: shared wording only. Shown as a secondary number.
        "wordingMatch": {"score": wording, "band": similarity.score_band(wording)},
        "clarityScore": metrics.resume_clarity(resume),
        "clarityBefore": clarity_before,
        "advice": advice,
        "entries": entries,
        "warnings": warnings,
        "pageCount": pages,
        "llmConfigured": llm.is_configured(),
        "llmProvider": llm.provider(),
    }
    if on_progress:
        on_progress(progress["total"], progress["total"], "Done")
    return evaluation, resume


def check_bullet(bullet: str, facts: list[str], context: str = "") -> dict:
    """Fact-guard flags and failed clarity checks for one bullet.

    flags: numbers and named terms not in `facts` (factcheck.unsupported_claims),
      plus the model judge's findings when RESUME_MAXXER_JUDGE=1.
    issues: names of the clarity checks it fails (metrics.bullet_issues).
    """
    if not bullet.strip():
        return {"flags": [], "issues": []}
    return {
        "flags": factcheck.unsupported_claims(bullet, facts, context, judge=factcheck.judge_enabled()),
        "issues": metrics.bullet_issues(bullet),
    }


def _with_original_bullets(resume: Resume) -> Resume:
    """Copy whose bullets are the user's originals, for the 'before' clarity score."""
    copy = Resume.from_dict(resume.to_dict())
    for entry in copy.experience + copy.projects:
        entry.bullets = list(entry.facts)
    return copy
