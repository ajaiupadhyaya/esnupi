import { useCallback, useEffect, useReducer, useRef } from "react";
import { useRouteTransition } from "@/components/layout/RouteTransition";
import {
  SIZE,
  WIN_VALUE,
  canMove,
  maxTile,
  move,
  newBoard,
  spawn,
  type Direction,
  type Tile,
} from "@/lib/mergeGame";
import "./resume.css";

const RESUME_PDF = "/reports/ajai-upadhyaya-resume.pdf";
const RESUME_FILENAME = "Ajai-Upadhyaya-Resume.pdf";
const UNLOCK_KEY = "ajh:resume-unlocked";
const BEST_KEY = "ajh:merge-best";
/** How long merged-away tiles stay on screen: the slide's length. */
const GHOST_MS = 130;

const WIN_LEVEL = Math.log2(WIN_VALUE);

function readStorage(key: string) {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStorage(key: string, value: string) {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    /* private mode: the win just isn't remembered */
  }
}

type State = {
  tiles: Tile[];
  ghosts: Tile[];
  score: number;
  best: number;
  moves: number;
  /** This game reached WIN_VALUE. */
  won: boolean;
  /** Dismissed the win sheet to carry on. */
  keepPlaying: boolean;
  over: boolean;
  /** Won now or on an earlier visit. */
  unlocked: boolean;
  /** Last thing worth reading aloud. */
  said: string;
};

type Action = { type: "move"; dir: Direction } | { type: "new" } | { type: "keep" } | { type: "settle" };

const DIR_WORD: Record<Direction, string> = { up: "Up", down: "Down", left: "Left", right: "Right" };

function init(): State {
  const best = Number(readStorage(BEST_KEY)) || 0;
  return {
    tiles: newBoard(),
    ghosts: [],
    score: 0,
    best,
    moves: 0,
    won: false,
    keepPlaying: false,
    over: false,
    unlocked: readStorage(UNLOCK_KEY) === "1",
    said: "",
  };
}

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "move": {
      if (state.over || (state.won && !state.keepPlaying)) return state;
      const result = move(state.tiles, action.dir);
      if (!result.moved) return state;
      const tiles = spawn(result.tiles);
      const score = state.score + result.gained;
      const justWon = !state.won && maxTile(tiles) >= WIN_VALUE;
      const over = !canMove(tiles);
      return {
        ...state,
        tiles,
        ghosts: result.ghosts,
        score,
        best: Math.max(state.best, score),
        moves: state.moves + 1,
        won: state.won || justWon,
        unlocked: state.unlocked || justWon,
        over,
        said: justWon
          ? `${WIN_VALUE}. The résumé is unlocked.`
          : over
            ? `No moves left. Score ${score}.`
            : `${DIR_WORD[action.dir]}. Score ${score}.`,
      };
    }
    case "new":
      return { ...init(), best: state.best, unlocked: state.unlocked, said: "New game." };
    case "keep":
      return { ...state, keepPlaying: true, said: "Keep playing." };
    case "settle":
      return state.ghosts.length ? { ...state, ghosts: [] } : state;
  }
}

const KEYS: Record<string, Direction> = {
  ArrowUp: "up",
  ArrowDown: "down",
  ArrowLeft: "left",
  ArrowRight: "right",
  w: "up",
  s: "down",
  a: "left",
  d: "right",
  W: "up",
  S: "down",
  A: "left",
  D: "right",
};

/** A plain click goes through the site's route transition; modified clicks stay native. */
function useInternalLink() {
  const routeTransition = useRouteTransition();
  return useCallback(
    (path: string) => (e: React.MouseEvent<HTMLAnchorElement>) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
      e.preventDefault();
      routeTransition.goto(path);
    },
    [routeTransition],
  );
}

/** Flat fill from a blue tint (2) to the full panel blue (WIN_VALUE); past it, black. */
function tileStyle(t: Tile): React.CSSProperties {
  const level = Math.log2(t.value);
  const pct = Math.round(6 + ((Math.min(level, WIN_LEVEL) - 1) / (WIN_LEVEL - 1)) * 94);
  const past = t.value > WIN_VALUE;
  return {
    "--r": t.row,
    "--c": t.col,
    "--fill": past ? "#000" : `color-mix(in srgb, var(--rsm-blue) ${pct}%, #f4f4f2)`,
    "--ink": past || pct >= 50 ? "#f4f4f2" : "#000",
  } as React.CSSProperties;
}

function TileView({ tile, ghost }: { tile: Tile; ghost?: boolean }) {
  const digits = String(tile.value).length;
  const cls = ["rsm-tile", ghost ? "is-ghost" : "", tile.fresh ? "is-fresh" : "", tile.merged ? "is-merged" : ""]
    .filter(Boolean)
    .join(" ");
  return (
    <div className={cls} style={tileStyle(tile)} aria-hidden>
      <div className="rsm-tile__face" data-digits={Math.min(digits, 4)}>
        <span className="rsm-tile__n">{tile.value}</span>
        <span className="rsm-tile__exp">
          2<sup>{Math.log2(tile.value)}</sup>
        </span>
      </div>
    </div>
  );
}

function describeBoard(tiles: Tile[]) {
  const at = new Map(tiles.map((t) => [t.row * SIZE + t.col, t.value]));
  const rows: string[] = [];
  for (let r = 0; r < SIZE; r++) {
    const cells: string[] = [];
    for (let c = 0; c < SIZE; c++) cells.push(String(at.get(r * SIZE + c) ?? "empty"));
    rows.push(`Row ${r + 1}: ${cells.join(", ")}`);
  }
  return `Board. ${rows.join(". ")}.`;
}

export default function Resume() {
  const go = useInternalLink();
  const [state, dispatch] = useReducer(reducer, undefined, init);
  const swipe = useRef<{ x: number; y: number; id: number } | null>(null);
  const largest = maxTile(state.tiles);

  /* Light field behind the page, same as the home page. */
  useEffect(() => {
    const el = document.documentElement;
    el.setAttribute("data-resume-page", "");
    return () => el.removeAttribute("data-resume-page");
  }, []);

  useEffect(() => {
    if (state.unlocked) writeStorage(UNLOCK_KEY, "1");
  }, [state.unlocked]);

  useEffect(() => {
    if (state.best > 0) writeStorage(BEST_KEY, String(state.best));
  }, [state.best]);

  useEffect(() => {
    if (!state.ghosts.length) return;
    const t = window.setTimeout(() => dispatch({ type: "settle" }), GHOST_MS);
    return () => window.clearTimeout(t);
  }, [state.ghosts]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const target = e.target as HTMLElement | null;
      if (target && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName))) return;
      const dir = KEYS[e.key];
      if (!dir) return;
      e.preventDefault();
      dispatch({ type: "move", dir });
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const onPointerDown = (e: React.PointerEvent) => {
    swipe.current = { x: e.clientX, y: e.clientY, id: e.pointerId };
  };
  const onPointerUp = (e: React.PointerEvent) => {
    const start = swipe.current;
    swipe.current = null;
    if (!start || start.id !== e.pointerId) return;
    const dx = e.clientX - start.x;
    const dy = e.clientY - start.y;
    if (Math.max(Math.abs(dx), Math.abs(dy)) < 24) return;
    const dir: Direction = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : dy > 0 ? "down" : "up";
    dispatch({ type: "move", dir });
  };

  const showWin = state.won && !state.keepPlaying;

  return (
    <div className="rsm-root">
      <header className="rsm-head">
        <nav className="rsm-bar" aria-label="Résumé">
          <a href="/" onClick={go("/")}>
            ← ajaiupadhyaya.com
          </a>
          <span>{state.unlocked ? "Unlocked" : "Locked"}</span>
        </nav>
        <h1 className="rsm-mark">Résumé</h1>
        <p className="rsm-cap">
          Slide the tiles. Equal tiles merge. Make a {WIN_VALUE} and the PDF is yours.
          <br />
          Arrow keys or WASD on a keyboard, swipe on a phone.
        </p>
      </header>

      <main className="rsm-main">
        <figure className="rsm-fig">
          <div
            className="rsm-board"
            role="img"
            aria-label={describeBoard(state.tiles)}
            data-lenis-prevent=""
            onPointerDown={onPointerDown}
            onPointerUp={onPointerUp}
            onPointerCancel={() => (swipe.current = null)}
          >
            <div className="rsm-cells" aria-hidden>
              {Array.from({ length: SIZE * SIZE }, (_, i) => (
                <span key={i} />
              ))}
            </div>
            <div className="rsm-tiles">
              {state.ghosts.map((t) => (
                <TileView key={t.id} tile={t} ghost />
              ))}
              {state.tiles.map((t) => (
                <TileView key={t.id} tile={t} />
              ))}
            </div>

            {showWin && (
              <div className="rsm-sheet rsm-sheet--win">
                <p className="rsm-sheet__big">{WIN_VALUE}</p>
                <p className="rsm-cap">
                  {state.moves} moves, score {state.score}.
                  <br />
                  The résumé is yours.
                </p>
                <div className="rsm-sheet__actions">
                  <a className="rsm-pill rsm-pill--solid" href={RESUME_PDF} download={RESUME_FILENAME}>
                    Download PDF
                  </a>
                  <button type="button" className="rsm-pill" onClick={() => dispatch({ type: "keep" })}>
                    Keep playing
                  </button>
                </div>
              </div>
            )}
            {state.over && (
              <div className="rsm-sheet rsm-sheet--over">
                <p className="rsm-sheet__big">Stuck.</p>
                <p className="rsm-cap">
                  No moves left. Largest tile {largest}
                  {state.won ? "" : `, ${WIN_VALUE} needed`}.
                </p>
                <div className="rsm-sheet__actions">
                  <button type="button" className="rsm-pill rsm-pill--solid" onClick={() => dispatch({ type: "new" })}>
                    Try again
                  </button>
                </div>
              </div>
            )}
          </div>
          <figcaption className="rsm-cap rsm-figcap">
            Fig. R. Sixteen cells, every tile a power of two. A 2 lands after each move, a 4 one time in ten.
          </figcaption>
        </figure>

        <aside className="rsm-side" aria-label="Game">
          <dl className="rsm-stats">
            <div>
              <dt>Score</dt>
              <dd>{state.score}</dd>
            </div>
            <div>
              <dt>Best</dt>
              <dd>{state.best}</dd>
            </div>
            <div>
              <dt>Moves</dt>
              <dd>{state.moves}</dd>
            </div>
            <div>
              <dt>Largest</dt>
              <dd>
                {largest}
                <span className="rsm-of"> / {WIN_VALUE}</span>
              </dd>
            </div>
          </dl>
          <div className="rsm-meter" aria-hidden>
            <span style={{ width: `${Math.min(100, (Math.log2(largest || 1) / WIN_LEVEL) * 100)}%` }} />
          </div>

          <button type="button" className="rsm-pill" onClick={() => dispatch({ type: "new" })}>
            New game
          </button>

          <div className={`rsm-prize${state.unlocked ? " is-open" : ""}`}>
            {state.unlocked ? (
              <>
                <p>
                  <b>Résumé, unlocked.</b> One page, PDF.
                </p>
                <p>
                  <a href={RESUME_PDF} download={RESUME_FILENAME}>
                    Download
                  </a>{" "}
                  <a href={RESUME_PDF} target="_blank" rel="noopener">
                    Open in a new tab
                  </a>
                </p>
              </>
            ) : (
              <p>
                <b>Résumé, locked.</b> It opens here the moment a {WIN_VALUE} appears on the board.
              </p>
            )}
          </div>

          <p className="rsm-sr" aria-live="polite">
            {state.said}
          </p>
        </aside>
      </main>
    </div>
  );
}
