import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useUpload } from "../context/UploadContext.jsx";
import BulletRow from "../components/BulletRow.jsx";
import DownloadMenu from "../components/DownloadMenu.jsx";
import Markdown from "../components/Markdown.jsx";
import ScoreCard from "../components/ScoreCard.jsx";
import { UNSCORABLE, getStatus } from "../api/client.js";
import { clearPrimary, getSubmission, setPrimary, updateSubmission } from "../history/historyStore.js";
import { clarityOf, reviewCounts } from "../review/bulletReview.js";

function Advice({ text }) {
  if (!text?.trim()) return <p className="muted">No writing advice is available for this submission.</p>;
  return <Markdown text={text} />;
}

function clarityCaption(before, after, edited) {
  if (before == null) return "How direct and specific your bullets are";
  const suffix = edited ? " (with your changes)" : "";
  const b = Math.round(before * 100);
  const a = Math.round(after * 100);
  if (a > b) return `Up from ${b}% in your original bullets${suffix}`;
  if (a < b) return `Down from ${b}% in your original bullets${suffix}`;
  return `Same as your original bullets${suffix}`;
}

function Chips({ items, kind }) {
  return <div className="chips">{items.map((k) => <span key={k} className={`chip ${kind}`}>{k}</span>)}</div>;
}

export default function ResultsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { setJobDescription } = useUpload();
  const [submission, setSubmission] = useState(undefined); // undefined = loading, null = missing
  const [actionError, setActionError] = useState("");
  const [canRegenerate, setCanRegenerate] = useState(false);

  const load = () => getSubmission(id).then(setSubmission);
  useEffect(() => { load(); }, [id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    getStatus().then((s) => setCanRegenerate(Boolean(s.llmConfigured))).catch(() => setCanRegenerate(false));
  }, []);

  if (submission === undefined) return <p className="muted">Loading…</p>;
  if (submission === null) {
    return (
      <section className="narrow center">
        <h1>Submission not found</h1>
        <p className="muted">It may have been removed to stay under the 30-submission limit.</p>
        <div className="actions">
          <Link to="/history" className="button primary">Go to history</Link>
          <Link to="/upload" className="button">Evaluate a resume</Link>
        </div>
      </section>
    );
  }

  const { evaluation: ev, fileName, createdAt, isPrimary } = submission;
  const alignment = ev.alignment ?? { score: UNSCORABLE, matchedKeywords: [], missingKeywords: [], summary: "" };
  const scored = alignment.score !== UNSCORABLE;

  const togglePrimary = async () => {
    setActionError("");
    try {
      await (isPrimary ? clearPrimary() : setPrimary(submission.id));
      load();
    } catch (err) {
      setActionError(err.message);
    }
  };


  // Save one bullet's choice into this submission in local history.
  const saveBullet = async (entryIndex, bulletIndex, next) => {
    const saved = await updateSubmission(submission.id, (s) => {
      s.evaluation.entries[entryIndex].bullets[bulletIndex] = next;
      return s;
    });
    if (!saved) throw new Error("This submission is no longer in your history.");
    setSubmission(saved);
  };

  const liveClarity = clarityOf(ev.entries);
  const counts = reviewCounts(ev.entries);

  return (
    <section>
      <div className="results-header">
        <div>
          <h1>Evaluation results {isPrimary && <span className="badge">Primary</span>}</h1>
          <p className="muted">{fileName} · {new Date(createdAt).toLocaleString()}</p>
        </div>
        <div className="actions results-actions">
          <DownloadMenu submission={submission} onError={setActionError} />
          <button className="button" onClick={() => { setJobDescription(submission.jobDescription); navigate("/upload"); }}>
            Reuse job description
          </button>
          <button className="button" onClick={togglePrimary}>
            {isPrimary ? "Unset primary resume" : "Set as primary resume"}
          </button>
        </div>
      </div>
      {actionError && <p className="notice error">{actionError}</p>}

      {ev.warnings?.length > 0 && (
        <div className="notice">
          {ev.warnings.map((w) => <p key={w}>{w}</p>)}
        </div>
      )}

      <div className="score-grid">
        <ScoreCard
          label="Job alignment (graded by the model)"
          percent={scored ? alignment.score : null}
          display={`${alignment.score}/100`}
          caption={scored ? `${alignment.band} alignment` : "Not graded (score: -1)"}
        >
          {alignment.summary && <p className="score-summary">{alignment.summary}</p>}
          {!scored && (
            <p className="score-summary muted">
              {canRegenerate
                ? "What to do: check that the job description is the full posting, then evaluate again."
                : "What to do: grading needs an Anthropic API key on the server. Ask whoever runs the app to add one, then evaluate again."}
            </p>
          )}
        </ScoreCard>
        <ScoreCard
          label="Clarity"
          percent={(liveClarity ?? ev.clarityScore) * 100}
          caption={clarityCaption(ev.clarityBefore, liveClarity ?? ev.clarityScore, counts.changed > 0)}
        />
        {ev.wordingMatch && (
          <ScoreCard
            label="Wording overlap"
            percent={ev.wordingMatch.score * 100}
            caption={`${ev.wordingMatch.band}. How many words you share with the posting. A rough check; the alignment grade is the one to trust.`}
          />
        )}
      </div>

      {(scored ? alignment.matchedKeywords.length > 0 || alignment.missingKeywords.length > 0 : alignment.missingKeywords?.length > 0) && (
        <div className="card">
          <h2>Job keywords</h2>
          {!scored && (
            <p className="muted small">
              The model couldn't grade this resume, so these come from comparing words in the posting with
              words in your resume. They're a rougher guide than the model's list.
            </p>
          )}
          {scored && alignment.matchedKeywords.length > 0 && (
            <>
              <h3>Shown in your resume</h3>
              <Chips items={alignment.matchedKeywords} kind="matched" />
            </>
          )}
          {alignment.missingKeywords.length > 0 && (
            <>
              <h3 className="spaced">Missing</h3>
              <Chips items={alignment.missingKeywords} kind="missing" />
              <p className="muted small">Only add a keyword if it's true for you.</p>
            </>
          )}
        </div>
      )}

      <div className="card">
        <h2>Writing advice</h2>
        <Advice text={ev.advice} />
      </div>

      <div className="card">
        <div className="review-head">
          <h2>Review your bullets</h2>
          {counts.total > 0 && (
            <p className="muted small">
              Pick the rewrite, your original, or your own wording for each bullet. Your choices are saved and used in the download.
              {" "}{counts.changed} of {counts.total} changed{counts.flagged > 0 ? ` · ${counts.flagged} still need${counts.flagged === 1 ? "s" : ""} a fact check` : ""}.
            </p>
          )}
        </div>
        {ev.entries.length === 0 && <p className="muted">No experience or project bullets were found.</p>}
        {ev.entries.map((entry, entryIndex) => (
          <div key={entry.section + entry.title} className="entry">
            <h3>{entry.title} <span className="muted">· {entry.section}</span></h3>
            {entry.bullets.map((b, bulletIndex) => (
              <BulletRow
                key={bulletIndex}
                bullet={b}
                entry={entry}
                jobDescription={submission.jobDescription}
                canRegenerate={canRegenerate}
                onChange={(next) => saveBullet(entryIndex, bulletIndex, next)}
              />
            ))}
          </div>
        ))}
      </div>
    </section>
  );
}
