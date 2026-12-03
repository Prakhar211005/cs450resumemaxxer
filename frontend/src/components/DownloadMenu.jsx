import { useEffect, useRef, useState } from "react";
import { EXPORT_FORMATS, downloadResume, exportResume } from "../api/client.js";

/**
 * "Download PDF" as the main action, with an arrow that opens the other formats.
 * Pass `submission` (an evaluation from history) or `resume` (a resume built on the Create page).
 * @param {{ submission?: object, resume?: object, onError: (message: string) => void }} props
 */
export default function DownloadMenu({ submission, resume, onError }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState("");
  const wrapRef = useRef(null);
  const toggleRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    const onClick = (e) => !wrapRef.current?.contains(e.target) && setOpen(false);
    const onKey = (e) => {
      if (e.key === "Escape") {
        setOpen(false);
        toggleRef.current?.focus();
      }
    };
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    wrapRef.current?.querySelector('[role="menuitem"]')?.focus();
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const download = async (format) => {
    setOpen(false);
    setBusy(format);
    onError("");
    try {
      await (resume ? exportResume(resume, format) : downloadResume(submission, format));
    } catch (err) {
      onError(err.message);
    } finally {
      setBusy("");
    }
  };

  const others = Object.entries(EXPORT_FORMATS).filter(([format]) => format !== "pdf");

  const onMenuKey = (e) => {
    const items = [...wrapRef.current.querySelectorAll('[role="menuitem"]')];
    const index = items.indexOf(document.activeElement);
    if (e.key === "ArrowDown") { e.preventDefault(); items[(index + 1) % items.length]?.focus(); }
    if (e.key === "ArrowUp") { e.preventDefault(); items[(index - 1 + items.length) % items.length]?.focus(); }
  };

  // Tabbing out of the menu closes it, like clicking elsewhere (W7).
  const onBlur = (e) => {
    if (open && !wrapRef.current?.contains(e.relatedTarget)) setOpen(false);
  };

  return (
    <div className="split-button" ref={wrapRef} onBlur={onBlur}>
      <button type="button" className="button primary split-main" onClick={() => download("pdf")} disabled={Boolean(busy)}>
        {busy === "pdf" ? "Preparing…" : "Download PDF"}
      </button>
      <button
        type="button"
        ref={toggleRef}
        className="button primary split-toggle"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label="More download formats"
        onClick={() => setOpen((o) => !o)}
        disabled={Boolean(busy)}
      >
        <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 4.5 6 8l3.5-3.5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /></svg>
      </button>
      {open && (
        <div className="split-menu" role="menu" aria-label="Download formats" onKeyDown={onMenuKey}>
          {others.map(([format, { label }]) => (
            <button key={format} type="button" role="menuitem" className="split-item" onClick={() => download(format)}>
              {label}
            </button>
          ))}
        </div>
      )}
      {busy && busy !== "pdf" && <span className="field-help">Preparing {EXPORT_FORMATS[busy].label}…</span>}
    </div>
  );
}
