import { useId, useState, type ReactNode } from "react";

/**
 * The open/closed state for a featured project on the home page. Features
 * start folded to a short row so the page reads as a portfolio first; the
 * "+" toggle (the same one Contact uses) opens the working figure below.
 */
export function useFeatureDrawer() {
  const [open, setOpen] = useState(false);
  const id = useId();
  return { open, id, toggle: () => setOpen((o) => !o) };
}

export function FeatureToggle({
  open,
  id,
  toggle,
  children,
}: {
  open: boolean;
  id: string;
  toggle: () => void;
  children: ReactNode;
}) {
  return (
    <button type="button" className="ajh-plus ajh-feature__toggle" aria-expanded={open} aria-controls={id} onClick={toggle}>
      <span aria-hidden>+</span>
      {children}
    </button>
  );
}

/**
 * The folding body. It stays in the DOM while closed (so the opening can
 * animate, and the prerender keeps the figure), but is `inert`, so keyboard
 * and screen-reader users never land inside a closed drawer.
 */
export function FeatureBody({ open, id, children }: { open: boolean; id: string; children: ReactNode }) {
  return (
    <div id={id} className={`ajh-feature__drawer${open ? " is-open" : ""}`} inert={!open}>
      <div>
        <div className="ajh-feature__body">{children}</div>
      </div>
    </div>
  );
}
