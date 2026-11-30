import { createContext, useContext, useEffect, useState } from "react";

/** Holds the in-flight upload between the Upload, Incompatible and Loading pages. */
const UploadContext = createContext(null);

// The Upload form survives a page reload (work plan W4). Browsers can't keep a
// picked file across a reload, so only its name is kept, to remind the student.
const DRAFT_KEY = "resume-maxxer.upload-draft";

function readDraft() {
  try {
    return JSON.parse(localStorage.getItem(DRAFT_KEY)) ?? {};
  } catch {
    return {};
  }
}

export function UploadProvider({ children }) {
  const [draft] = useState(readDraft);
  const [file, setFile] = useState(null);
  const [jobDescription, setJobDescription] = useState(draft.jobDescription ?? "");
  const [usePrimary, setUsePrimary] = useState(Boolean(draft.usePrimary)); // evaluate the saved primary instead of a file
  const [makePrimary, setMakePrimary] = useState(Boolean(draft.makePrimary)); // save this upload as the primary resume
  const [previousFileName, setPreviousFileName] = useState(draft.fileName ?? ""); // picked before a reload
  // The in-flight evaluation, started once by the Upload page: { promise, controller } or null.
  // The Loading page only waits on it, so re-rendering or re-mounting never sends a second request.
  const [pending, setPending] = useState(null);
  const [progress, setProgress] = useState(null); // latest { done, total, label } streamed from the API
  const [rejection, setRejection] = useState(""); // why the last file was incompatible

  const fileName = file?.name ?? previousFileName;
  useEffect(() => {
    try {
      // An empty form needs no saving, so "Clear all my data" (W6) leaves nothing behind.
      if (jobDescription || usePrimary || makePrimary || fileName)
        localStorage.setItem(DRAFT_KEY, JSON.stringify({ jobDescription, usePrimary, makePrimary, fileName }));
      else localStorage.removeItem(DRAFT_KEY);
    } catch {
      // Storage blocked or full: the form still works, it just won't survive a reload.
    }
  }, [jobDescription, usePrimary, makePrimary, fileName]);

  const pickFile = (picked) => {
    setFile(picked);
    setPreviousFileName("");
  };

  const reset = () => {
    setFile(null);
    setPreviousFileName("");
    setUsePrimary(false);
    setMakePrimary(false);
    setPending(null);
    setProgress(null);
    setRejection("");
  };

  return (
    <UploadContext.Provider
      value={{
        file, setFile: pickFile,
        previousFileName,
        jobDescription, setJobDescription,
        usePrimary, setUsePrimary,
        makePrimary, setMakePrimary,
        pending, setPending,
        progress, setProgress,
        rejection, setRejection,
        reset,
      }}
    >
      {children}
    </UploadContext.Provider>
  );
}

export function useUpload() {
  return useContext(UploadContext);
}
