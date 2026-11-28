import { useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { IncompatibleFileError, getStatus } from "../api/client.js";
import { useUpload } from "../context/UploadContext.jsx";

function formatSeconds(seconds) {
  return seconds < 60 ? `${seconds} s` : `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
}

export default function LoadingPage() {
  const navigate = useNavigate();
  const { file, usePrimary, pending, setPending, progress, setRejection, reset } = useUpload();
  const [error, setError] = useState("");
  const [elapsed, setElapsed] = useState(0);
  const [llmConfigured, setLlmConfigured] = useState(null); // null until the server says; avoids a wrong estimate flashing

  useEffect(() => {
    getStatus().then((s) => setLlmConfigured(Boolean(s.llmConfigured))).catch(() => setLlmConfigured(true));
  }, []);

  // The request was started by the Upload page; this only waits for it. Cleanup
  // ignores a stale result instead of aborting, so React StrictMode's double
  // mount in development doesn't cancel and resend the request.
  useEffect(() => {
    if (!pending) return;
    let active = true;
    const started = Date.now();
    const clock = setInterval(() => setElapsed(Math.round((Date.now() - started) / 1000)), 1000);

    pending.promise
      .then((submission) => {
        if (!active) return;
        navigate(`/results/${submission.id}`, { replace: true });
        reset();
      })
      .catch((err) => {
        if (!active || err.name === "AbortError") return;
        if (err instanceof IncompatibleFileError) {
          setRejection(err.message);
          navigate("/incompatible", { replace: true });
          return;
        }
        setError(err.message || "Something went wrong.");
      })
      .finally(() => clearInterval(clock));

    return () => {
      active = false;
      clearInterval(clock);
    };
  }, [pending]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!pending && !error) return <Navigate to="/upload" replace />;

  const backToUpload = () => {
    pending?.controller.abort();
    setPending(null);
    navigate("/upload");
  };

  if (error) {
    return (
      <section className="narrow center">
        <div className="status-icon error" aria-hidden>!</div>
        <h1>Evaluation failed</h1>
        <p>{error}</p>
        <div className="actions">
          <button className="button primary" onClick={backToUpload}>Back to upload</button>
        </div>
      </section>
    );
  }

  // Progress comes from the API as each step finishes (see evaluate.py).
  const percent = progress ? Math.round((progress.done / Math.max(progress.total, 1)) * 100) : 0;
  const label = progress?.label ?? "Uploading your resume";

  return (
    <section className="narrow center">
      <h1>Evaluating {usePrimary ? "your primary resume" : file?.name}</h1>
      <p className="muted">
        {llmConfigured === null ? "" : llmConfigured ? "This usually takes 30 to 60 seconds. " : "This takes a few seconds. "}
        You can leave this page open.
      </p>

      <div className="progress">
        <div
          className="progress-track"
          role="progressbar"
          aria-label="Evaluation progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={percent}
          aria-valuetext={`${percent}%: ${label}`}
        >
          <div className="progress-fill" style={{ width: `${Math.max(percent, 3)}%` }} />
        </div>
        <div className="progress-meta">
          <span aria-live="polite">
            {progress ? `Step ${Math.min(progress.done + 1, progress.total)} of ${progress.total}: ${label}` : label}
          </span>
          <span className="muted">{formatSeconds(elapsed)}</span>
        </div>
      </div>

      <div className="actions">
        <button className="button" onClick={backToUpload}>Cancel</button>
      </div>
    </section>
  );
}
