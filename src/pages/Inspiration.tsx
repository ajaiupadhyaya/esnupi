import type { Session } from "@supabase/supabase-js";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useRouteTransition } from "@/components/layout/RouteTransition";
import {
  deleteItem,
  getSession,
  hasInspirationBackend,
  isEditor,
  loadItems,
  MAX_BLURB_LENGTH,
  onAuthChange,
  publicUrl,
  signIn,
  signOut,
  updateBlurb,
  uploadImage,
  type InspirationItem,
} from "@/lib/inspirationStore";
import "@/styles/google-fonts.css";
import "./inspiration.css";

/* /inspiration — a wall of pictures. Anyone can look. Signed in as an editor,
 * the whole page becomes a drop target: drag files anywhere (or paste, or use
 * the button), they're resized in the browser, uploaded, and take their place
 * at the top of the wall. Each picture can carry a short blurb. */

type Pending = {
  key: string;
  name: string;
  previewUrl: string;
  error?: string;
};

type Tile =
  | { kind: "item"; item: InspirationItem; ratio: number }
  | { kind: "pending"; pending: Pending; ratio: number };

const UPLOAD_CONCURRENCY = 3;

/* --------------------------------------------------------------- columns -- */

/* Same breakpoints as /film so the two pages feel like siblings. */
function columnsFor(width: number) {
  if (width > 1440) return 5;
  if (width > 1024) return 4;
  if (width > 640) return 3;
  return 2;
}

function useColumnCount() {
  const [cols, setCols] = useState(() =>
    typeof window === "undefined" ? 3 : columnsFor(window.innerWidth),
  );
  useEffect(() => {
    const onResize = () => setCols(columnsFor(window.innerWidth));
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);
  return cols;
}

/* Masonry that still reads left-to-right: each tile goes into whichever column
 * is currently shortest. Heights come from the stored width/height, so this
 * runs before any image has loaded and nothing jumps when they arrive. */
function distribute(tiles: Tile[], cols: number, withBlurbs: boolean): Tile[][] {
  const columns: Tile[][] = Array.from({ length: cols }, () => []);
  const heights = new Array<number>(cols).fill(0);
  for (const tile of tiles) {
    let target = 0;
    for (let c = 1; c < cols; c++) if (heights[c] < heights[target] - 0.001) target = c;
    columns[target].push(tile);
    const hasCaption = withBlurbs || (tile.kind === "item" && tile.item.blurb.length > 0);
    heights[target] += tile.ratio + (hasCaption ? 0.18 : 0.04);
  }
  return columns;
}

function ratioOf(item: InspirationItem) {
  return item.width && item.height ? item.height / item.width : 1;
}

/* ------------------------------------------------------------------ page -- */

export default function Inspiration() {
  const routeTransition = useRouteTransition();
  const cols = useColumnCount();

  const [items, setItems] = useState<InspirationItem[]>([]);
  const [loadState, setLoadState] = useState<"loading" | "ready" | "failed">(
    hasInspirationBackend ? "loading" : "ready",
  );
  const [session, setSession] = useState<Session | null>(null);
  const [editor, setEditor] = useState(false);
  const [showLogin, setShowLogin] = useState(
    () => typeof window !== "undefined" && window.location.hash === "#edit",
  );
  const [pending, setPending] = useState<Pending[]>([]);
  const [dragging, setDragging] = useState(false);
  const [viewIndex, setViewIndex] = useState<number | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  /* Plain-document page, light or dark with the device — same as /film. */
  useEffect(() => {
    const el = document.documentElement;
    el.setAttribute("data-inspiration-page", "");
    return () => el.removeAttribute("data-inspiration-page");
  }, []);

  useEffect(() => {
    let cancelled = false;
    if (!hasInspirationBackend) return;
    loadItems()
      .then((rows) => {
        if (cancelled) return;
        setItems(rows);
        setLoadState("ready");
      })
      .catch(() => !cancelled && setLoadState("failed"));
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    void getSession().then(setSession);
    return onAuthChange(setSession);
  }, []);

  useEffect(() => {
    let cancelled = false;
    if (!session) {
      setEditor(false);
      return;
    }
    void isEditor().then((ok) => !cancelled && setEditor(ok));
    return () => {
      cancelled = true;
    };
  }, [session]);

  /* ------------------------------------------------------------- upload -- */

  const addFiles = useCallback((files: File[]) => {
    const images = files.filter((f) => f.type.startsWith("image/"));
    if (images.length === 0) return;

    const jobs = images.map((file) => ({
      file,
      pending: {
        key: crypto.randomUUID(),
        name: file.name || "pasted image",
        previewUrl: URL.createObjectURL(file),
      } satisfies Pending,
    }));
    // Newest at the top, in the order they were dropped.
    setPending((prev) => [...jobs.map((j) => j.pending).reverse(), ...prev]);

    let next = 0;
    const worker = async () => {
      while (next < jobs.length) {
        const job = jobs[next++];
        try {
          const item = await uploadImage(job.file);
          setItems((prev) => [item, ...prev]);
          setPending((prev) => prev.filter((p) => p.key !== job.pending.key));
          URL.revokeObjectURL(job.pending.previewUrl);
        } catch (err) {
          const message = err instanceof Error ? err.message : "Upload failed.";
          setPending((prev) =>
            prev.map((p) => (p.key === job.pending.key ? { ...p, error: message } : p)),
          );
        }
      }
    };
    for (let i = 0; i < Math.min(UPLOAD_CONCURRENCY, jobs.length); i++) void worker();
  }, []);

  const dismissPending = useCallback((key: string) => {
    setPending((prev) => {
      const gone = prev.find((p) => p.key === key);
      if (gone) URL.revokeObjectURL(gone.previewUrl);
      return prev.filter((p) => p.key !== key);
    });
  }, []);

  /* Drag files anywhere on the page. A depth counter, because dragenter and
   * dragleave fire for every child element the pointer crosses. */
  useEffect(() => {
    if (!editor) return;
    let depth = 0;
    const hasFiles = (e: DragEvent) => Array.from(e.dataTransfer?.types ?? []).includes("Files");

    const onEnter = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      depth++;
      setDragging(true);
    };
    const onOver = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
    };
    const onLeave = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      depth = Math.max(0, depth - 1);
      if (depth === 0) setDragging(false);
    };
    const onDrop = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      depth = 0;
      setDragging(false);
      addFiles(Array.from(e.dataTransfer?.files ?? []));
    };
    const onPaste = (e: ClipboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target?.closest("input, textarea")) return;
      const files = Array.from(e.clipboardData?.files ?? []);
      if (files.length) {
        e.preventDefault();
        addFiles(files);
      }
    };

    window.addEventListener("dragenter", onEnter);
    window.addEventListener("dragover", onOver);
    window.addEventListener("dragleave", onLeave);
    window.addEventListener("drop", onDrop);
    window.addEventListener("paste", onPaste);
    return () => {
      window.removeEventListener("dragenter", onEnter);
      window.removeEventListener("dragover", onOver);
      window.removeEventListener("dragleave", onLeave);
      window.removeEventListener("drop", onDrop);
      window.removeEventListener("paste", onPaste);
      setDragging(false);
    };
  }, [editor, addFiles]);

  /* --------------------------------------------------------- edit/remove -- */

  const saveBlurb = useCallback(async (id: string, blurb: string) => {
    await updateBlurb(id, blurb);
    setItems((prev) => prev.map((it) => (it.id === id ? { ...it, blurb: blurb.trim() } : it)));
  }, []);

  const remove = useCallback(async (item: InspirationItem) => {
    if (!window.confirm("Remove this picture from the wall?")) return;
    try {
      await deleteItem(item);
      setItems((prev) => prev.filter((it) => it.id !== item.id));
    } catch (err) {
      window.alert(err instanceof Error ? err.message : "Couldn't remove it.");
    }
  }, []);

  /* ------------------------------------------------------------- layout -- */

  const columns = useMemo(() => {
    const tiles: Tile[] = [
      ...(editor ? pending : []).map((p) => ({ kind: "pending" as const, pending: p, ratio: 1 })),
      ...items.map((item) => ({ kind: "item" as const, item, ratio: ratioOf(item) })),
    ];
    return distribute(tiles, cols, editor);
  }, [items, pending, editor, cols]);

  const goHome = useCallback(
    (e: React.MouseEvent<HTMLAnchorElement>) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
      e.preventDefault();
      routeTransition.goto("/");
    },
    [routeTransition],
  );

  const uploading = pending.filter((p) => !p.error).length;

  return (
    <main className="insp-root" data-editing={editor ? "" : undefined}>
      <header className="insp-masthead">
        <nav className="insp-nav">
          <a href="/" className="insp-link" onClick={goHome}>
            <span aria-hidden>←</span> ajaiupadhyaya.com
          </a>
          <span className="insp-muted insp-mono">
            {String(items.length).padStart(3, "0")} pictures
          </span>
        </nav>
        <h1 className="insp-title">Inspiration</h1>
        <p className="insp-desc">Things I keep coming back to.</p>
      </header>

      {editor ? (
        <section className="insp-toolbar" aria-label="Add pictures">
          <button
            type="button"
            className="insp-button"
            onClick={() => fileInputRef.current?.click()}
          >
            Add pictures…
          </button>
          <span className="insp-muted">
            {uploading > 0
              ? `Uploading ${uploading}…`
              : "or drag them anywhere onto this page, or paste."}
          </span>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            multiple
            hidden
            onChange={(e) => {
              addFiles(Array.from(e.target.files ?? []));
              e.target.value = "";
            }}
          />
        </section>
      ) : null}

      {loadState === "failed" ? (
        <p className="insp-muted">The wall didn't load. Try refreshing.</p>
      ) : loadState === "loading" ? (
        <p className="insp-muted" aria-live="polite">Loading…</p>
      ) : items.length === 0 && pending.length === 0 ? (
        <p className="insp-muted">
          {editor ? "Nothing here yet. Drop some pictures onto the page." : "Nothing pinned up yet."}
        </p>
      ) : (
        <div className="insp-wall" style={{ "--insp-cols": cols } as React.CSSProperties}>
          {columns.map((column, c) => (
            <div className="insp-column" key={c}>
              {column.map((tile) =>
                tile.kind === "pending" ? (
                  <PendingCard
                    key={tile.pending.key}
                    pending={tile.pending}
                    onDismiss={dismissPending}
                  />
                ) : (
                  <WallCard
                    key={tile.item.id}
                    item={tile.item}
                    editing={editor}
                    onOpen={() => setViewIndex(items.indexOf(tile.item))}
                    onSave={saveBlurb}
                    onRemove={remove}
                  />
                ),
              )}
            </div>
          ))}
        </div>
      )}

      <hr className="insp-hr" />

      <footer className="insp-footer">
        <span>ajai upadhyaya</span>
        <AccountControls
          session={session}
          editor={editor}
          showLogin={showLogin}
          onShowLogin={() => setShowLogin(true)}
          onHideLogin={() => setShowLogin(false)}
        />
      </footer>

      {dragging ? (
        <div className="insp-drop" aria-hidden>
          <span>Drop to add to the wall</span>
        </div>
      ) : null}

      {viewIndex !== null && items[viewIndex] ? (
        <Viewer
          items={items}
          index={viewIndex}
          onIndexChange={setViewIndex}
          onClose={() => setViewIndex(null)}
        />
      ) : null}
    </main>
  );
}

/* ----------------------------------------------------------------- cards -- */

function WallCard({
  item,
  editing,
  onOpen,
  onSave,
  onRemove,
}: {
  item: InspirationItem;
  editing: boolean;
  onOpen: () => void;
  onSave: (id: string, blurb: string) => Promise<void>;
  onRemove: (item: InspirationItem) => void;
}) {
  const [draft, setDraft] = useState(item.blurb);
  const [status, setStatus] = useState<"idle" | "saving" | "saved" | "error">("idle");

  useEffect(() => setDraft(item.blurb), [item.blurb]);

  const commit = async () => {
    if (draft.trim() === item.blurb) return;
    setStatus("saving");
    try {
      await onSave(item.id, draft);
      setStatus("saved");
      window.setTimeout(() => setStatus((s) => (s === "saved" ? "idle" : s)), 1500);
    } catch {
      setStatus("error");
    }
  };

  return (
    <figure className="insp-card">
      <button type="button" className="insp-card__image" onClick={onOpen} aria-label="View larger">
        <img
          src={publicUrl(item.storage_path)}
          alt={item.blurb || ""}
          width={item.width ?? undefined}
          height={item.height ?? undefined}
          loading="lazy"
          decoding="async"
        />
      </button>
      {editing ? (
        <div className="insp-card__edit">
          <textarea
            className="insp-textarea"
            value={draft}
            placeholder="Write a little something…"
            maxLength={MAX_BLURB_LENGTH}
            rows={2}
            onChange={(e) => setDraft(e.target.value)}
            onBlur={() => void commit()}
          />
          <div className="insp-card__row">
            <span className="insp-muted insp-small" aria-live="polite">
              {status === "saving"
                ? "Saving…"
                : status === "saved"
                  ? "Saved"
                  : status === "error"
                    ? "Didn't save — click away to retry"
                    : ""}
            </span>
            <button type="button" className="insp-text-button" onClick={() => onRemove(item)}>
              Remove
            </button>
          </div>
        </div>
      ) : item.blurb ? (
        <figcaption className="insp-card__caption">{item.blurb}</figcaption>
      ) : null}
    </figure>
  );
}

function PendingCard({ pending, onDismiss }: { pending: Pending; onDismiss: (key: string) => void }) {
  return (
    <figure className="insp-card insp-card--pending" data-error={pending.error ? "" : undefined}>
      <div className="insp-card__image">
        <img src={pending.previewUrl} alt="" />
      </div>
      <div className="insp-card__row">
        <span className="insp-muted insp-small">{pending.error ?? "Uploading…"}</span>
        {pending.error ? (
          <button type="button" className="insp-text-button" onClick={() => onDismiss(pending.key)}>
            Dismiss
          </button>
        ) : null}
      </div>
    </figure>
  );
}

/* --------------------------------------------------------------- account -- */

function AccountControls({
  session,
  editor,
  showLogin,
  onShowLogin,
  onHideLogin,
}: {
  session: Session | null;
  editor: boolean;
  showLogin: boolean;
  onShowLogin: () => void;
  onHideLogin: () => void;
}) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (session) {
    return (
      <span className="insp-account">
        {editor ? "Editing" : "Signed in, but this account can't edit the wall."}{" "}
        <button type="button" className="insp-text-button" onClick={() => void signOut()}>
          Sign out
        </button>
      </span>
    );
  }

  if (!showLogin) {
    return (
      <button type="button" className="insp-text-button insp-muted" onClick={onShowLogin}>
        edit
      </button>
    );
  }

  if (!hasInspirationBackend) {
    return <span className="insp-muted">Editing needs Supabase configured.</span>;
  }

  return (
    <form
      className="insp-login"
      onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        setError(null);
        try {
          await signIn(email.trim(), password);
          setPassword("");
        } catch (err) {
          setError(err instanceof Error ? err.message : "Couldn't sign in.");
        } finally {
          setBusy(false);
        }
      }}
    >
      <input
        className="insp-input"
        type="email"
        autoComplete="username"
        placeholder="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        required
      />
      <input
        className="insp-input"
        type="password"
        autoComplete="current-password"
        placeholder="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        required
      />
      <button type="submit" className="insp-button" disabled={busy}>
        {busy ? "Signing in…" : "Sign in"}
      </button>
      <button type="button" className="insp-text-button insp-muted" onClick={onHideLogin}>
        cancel
      </button>
      {error ? <span className="insp-error">{error}</span> : null}
    </form>
  );
}

/* ---------------------------------------------------------------- viewer -- */

function Viewer({
  items,
  index,
  onIndexChange,
  onClose,
}: {
  items: InspirationItem[];
  index: number;
  onIndexChange: (i: number) => void;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const item = items[index];

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    dialog.showModal();
    return () => dialog.close();
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "ArrowRight") onIndexChange((index + 1) % items.length);
      if (e.key === "ArrowLeft") onIndexChange((index - 1 + items.length) % items.length);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [index, items.length, onIndexChange]);

  return (
    <dialog
      ref={ref}
      className="insp-viewer"
      data-lenis-prevent
      onClose={onClose}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <figure className="insp-viewer__figure">
        <img src={publicUrl(item.storage_path)} alt={item.blurb || ""} />
        {item.blurb ? <figcaption>{item.blurb}</figcaption> : null}
      </figure>
      <nav className="insp-viewer__nav">
        <button
          type="button"
          className="insp-text-button"
          onClick={() => onIndexChange((index - 1 + items.length) % items.length)}
        >
          ← prev
        </button>
        <span className="insp-mono insp-small">
          {index + 1} / {items.length}
        </span>
        <button
          type="button"
          className="insp-text-button"
          onClick={() => onIndexChange((index + 1) % items.length)}
        >
          next →
        </button>
        <button type="button" className="insp-text-button" onClick={onClose}>
          close
        </button>
      </nav>
    </dialog>
  );
}
