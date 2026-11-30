/**
 * Privacy notice and "clear all my data" (work plan story W6).
 *
 * Everything this app keeps lives in this browser's localStorage under keys
 * starting with "resume-maxxer." (history, saved job descriptions, the upload
 * draft, and whether the notice was acknowledged). The server stores nothing.
 */

const PREFIX = "resume-maxxer.";
const ACK_KEY = `${PREFIX}privacy-ack`;

export function hasAcknowledgedPrivacy() {
  try {
    return localStorage.getItem(ACK_KEY) === "1";
  } catch {
    return false;
  }
}

export function acknowledgePrivacy() {
  try {
    localStorage.setItem(ACK_KEY, "1");
  } catch {
    // Storage blocked (private window): the notice shows again next time.
  }
}

/** Remove every key this app wrote. Returns how many were removed. */
export function clearAllData() {
  try {
    const keys = [];
    for (let i = 0; i < localStorage.length; i += 1) {
      const key = localStorage.key(i);
      if (key?.startsWith(PREFIX)) keys.push(key);
    }
    keys.forEach((key) => localStorage.removeItem(key));
    return keys.length;
  } catch {
    return 0;
  }
}
