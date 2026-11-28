/**
 * Per-bullet review (work plan W2 and W3).
 *
 * Each bullet in a saved evaluation can carry the student's choice:
 *   choice: "revised" (default) | "original" | "edited"
 *   edited, editedFlags, editedIssues: the student's own wording and its checks
 * The Results page, the clarity score, and the .docx download all read the
 * "effective" bullet through effectiveBullet(), so they always agree.
 */

export const CHECK_COUNT = 5; // matches metrics.CHECK_COUNT

/** Plain-language help for each clarity check name from metrics.bullet_issues. */
export const ISSUE_HELP = {
  "no action verb": "Start with an action verb, like Built, Led, Analyzed, or Organized.",
  length: "Aim for 6 to 30 words: long enough to say what you did, short enough to skim.",
  "first person": "Drop I, me, my, we, and our. Resume bullets leave out the subject.",
  filler: "Cut filler like \"responsible for\", \"worked on\", or \"various\". Say what you did.",
  "not quantified": "Add a number if you have a real one: people, hours, items, or a percentage.",
};

/** @returns {{ text: string, flags: string[], issues: string[]|null, choice: string }} */
export function effectiveBullet(b) {
  const choice = b.choice ?? "revised";
  if (choice === "original") {
    return { text: b.original, flags: [], issues: b.originalIssues ?? null, choice };
  }
  if (choice === "edited") {
    return { text: b.edited ?? "", flags: b.editedFlags ?? [], issues: b.editedIssues ?? null, choice };
  }
  return { text: b.revised, flags: b.flags ?? [], issues: b.issues ?? null, choice };
}

/** Plain-language fact warning, or "" when nothing is flagged. */
export function describeFlags(flags) {
  if (!flags?.length) return "";
  const quoted = flags.map((f) => `"${f}"`);
  const list = quoted.length === 1 ? quoted[0] : `${quoted.slice(0, -1).join(", ")} and ${quoted.at(-1)}`;
  const verb = flags.length === 1 ? "isn't" : "aren't";
  return `${list} ${verb} in what you wrote. Keep ${flags.length === 1 ? "it" : "them"} only if true; otherwise use your original or edit the bullet.`;
}

/**
 * Clarity (0..1) of the bullets the student kept, or null for submissions
 * saved before per-bullet checks existed.
 */
export function clarityOf(entries) {
  const kept = entries.flatMap((e) => e.bullets.map(effectiveBullet)).filter((b) => b.text?.trim());
  if (!kept.length || kept.some((b) => !Array.isArray(b.issues))) return null;
  return kept.reduce((sum, b) => sum + (1 - b.issues.length / CHECK_COUNT), 0) / kept.length;
}

/**
 * The resume to export: revisedResume with each entry's bullets replaced by
 * the student's choices. evaluate.py lists entries as experience, then
 * projects, in the same order as revisedResume.
 */
export function finalResume(submission) {
  const resume = structuredClone(submission.revisedResume);
  const targets = [...(resume.experience ?? []), ...(resume.projects ?? [])];
  submission.evaluation.entries.forEach((entry, i) => {
    if (targets[i]) {
      targets[i].bullets = entry.bullets.map((b) => effectiveBullet(b).text?.trim()).filter(Boolean);
    }
  });
  return resume;
}

/** Counts for the review summary line. */
export function reviewCounts(entries) {
  const all = entries.flatMap((e) => e.bullets);
  const changed = all.filter((b) => (b.choice ?? "revised") !== "revised").length;
  const flagged = all.map(effectiveBullet).filter((b) => b.flags.length).length;
  return { total: all.length, changed, flagged };
}
