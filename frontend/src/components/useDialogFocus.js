import { useEffect } from "react";

const FOCUSABLE = 'a[href], button:not([disabled]), textarea, input, select, iframe, [tabindex]:not([tabindex="-1"])';

/**
 * Keyboard behaviour for a modal dialog (W7): Escape closes it, Tab and
 * Shift+Tab stay inside it, and focus goes back to whatever opened it.
 * @param {React.RefObject<HTMLElement>} ref  the dialog element
 * @param {boolean} open
 * @param {() => void} onClose
 */
export default function useDialogFocus(ref, open, onClose) {
  useEffect(() => {
    if (!open) return;
    // Remember the opener before moving focus into the dialog (so no autoFocus
    // inside the dialog: it would run first and hide the opener).
    const opener = document.activeElement;
    ref.current?.querySelector(FOCUSABLE)?.focus();
    const onKey = (e) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
        return;
      }
      if (e.key !== "Tab" || !ref.current) return;
      const items = [...ref.current.querySelectorAll(FOCUSABLE)];
      if (items.length === 0) return;
      const first = items[0];
      const last = items.at(-1);
      const inside = ref.current.contains(document.activeElement);
      if (e.shiftKey && (document.activeElement === first || !inside)) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && (document.activeElement === last || !inside)) {
        e.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      if (opener instanceof HTMLElement && opener.isConnected) opener.focus();
    };
  }, [open]); // eslint-disable-line react-hooks/exhaustive-deps
}
