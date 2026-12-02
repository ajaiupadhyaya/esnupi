import type { ReactNode } from "react";
import type { InternalLink } from "@/components/basis/useInternalLink";

/** The blue BASIS band, shared by the issues (/basis) and the Field Guide (/basis/guide). */
export function BasisMasthead({ go, caption }: { go: InternalLink; caption: ReactNode }) {
  return (
    <header className="bas-head">
      <nav className="bas-bar" aria-label="BASIS">
        <a href="/" onClick={go("/")}>
          ← ajaiupadhyaya.com
        </a>
        <span className="bas-bar__group">
          <a href="/basis" onClick={go("/basis")}>
            All issues
          </a>
          <a href="/basis/guide" onClick={go("/basis/guide")}>
            Field Guide
          </a>
        </span>
      </nav>
      <a className="bas-mark" href="/basis" onClick={go("/basis")}>
        BASIS
      </a>
      <p className="bas-cap">{caption}</p>
    </header>
  );
}
