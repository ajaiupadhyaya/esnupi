/**
 * The tile-merging game behind /resume. Pure functions, no React: a 4×4 board,
 * slide every tile one way, equal neighbours merge once per move, a 2 (or, one
 * time in ten, a 4) lands in an empty cell after every move that changed
 * something. Reaching WIN_VALUE unlocks the résumé.
 */

export const SIZE = 4;
export const WIN_VALUE = 512;

export type Direction = "up" | "down" | "left" | "right";

export type Tile = {
  id: number;
  value: number;
  row: number;
  col: number;
  /** Spawned after the last move: fades in. */
  fresh?: boolean;
  /** Made by a merge on the last move: pops. */
  merged?: boolean;
};

export type MoveResult = {
  /** The board after the move (before the next spawn). */
  tiles: Tile[];
  /** Tiles that merged away, at the cell they slid into; draw them under the board for one beat. */
  ghosts: Tile[];
  gained: number;
  moved: boolean;
};

let nextId = 1;
const newId = () => nextId++;

export type Rng = () => number;

export function spawn(tiles: Tile[], rng: Rng = Math.random): Tile[] {
  const taken = new Set(tiles.map((t) => t.row * SIZE + t.col));
  const empty: number[] = [];
  for (let i = 0; i < SIZE * SIZE; i++) if (!taken.has(i)) empty.push(i);
  if (empty.length === 0) return tiles;
  const cell = empty[Math.floor(rng() * empty.length)];
  const value = rng() < 0.9 ? 2 : 4;
  return [...tiles, { id: newId(), value, row: Math.floor(cell / SIZE), col: cell % SIZE, fresh: true }];
}

export function newBoard(rng: Rng = Math.random): Tile[] {
  return spawn(spawn([], rng), rng);
}

/** Cells of one line, in the order tiles travel toward (the leading edge first). */
function line(dir: Direction, k: number): [number, number][] {
  const out: [number, number][] = [];
  for (let i = 0; i < SIZE; i++) {
    if (dir === "left") out.push([k, i]);
    else if (dir === "right") out.push([k, SIZE - 1 - i]);
    else if (dir === "up") out.push([i, k]);
    else out.push([SIZE - 1 - i, k]);
  }
  return out;
}

export function move(tiles: Tile[], dir: Direction): MoveResult {
  const grid = new Map<number, Tile>();
  for (const t of tiles) grid.set(t.row * SIZE + t.col, t);

  const next: Tile[] = [];
  const ghosts: Tile[] = [];
  let gained = 0;
  let moved = false;

  for (let k = 0; k < SIZE; k++) {
    const cells = line(dir, k);
    const inLine = cells.map(([r, c]) => grid.get(r * SIZE + c)).filter((t): t is Tile => Boolean(t));
    let slot = 0;
    /** The last tile placed in this line, if it can still take a merge. */
    let open: { tile: Tile; source: Tile } | null = null;

    for (const t of inLine) {
      if (open && open.tile.value === t.value) {
        const [row, col] = cells[slot - 1];
        const value = t.value * 2;
        // Swap the placed tile for a new merged one; both parents become ghosts at that cell.
        const merged: Tile = { id: newId(), value, row, col, merged: true };
        next[next.indexOf(open.tile)] = merged;
        ghosts.push({ ...open.source, row, col, fresh: false, merged: false });
        ghosts.push({ ...t, row, col, fresh: false, merged: false });
        gained += value;
        moved = true;
        open = null;
        continue;
      }
      const [row, col] = cells[slot++];
      if (row !== t.row || col !== t.col) moved = true;
      const placed: Tile = { id: t.id, value: t.value, row, col };
      next.push(placed);
      open = { tile: placed, source: t };
    }
  }

  return { tiles: moved ? next : tiles, ghosts, gained, moved };
}

export function canMove(tiles: Tile[]): boolean {
  if (tiles.length < SIZE * SIZE) return true;
  const at = new Map<number, number>();
  for (const t of tiles) at.set(t.row * SIZE + t.col, t.value);
  for (let r = 0; r < SIZE; r++) {
    for (let c = 0; c < SIZE; c++) {
      const v = at.get(r * SIZE + c);
      if (c + 1 < SIZE && at.get(r * SIZE + c + 1) === v) return true;
      if (r + 1 < SIZE && at.get((r + 1) * SIZE + c) === v) return true;
    }
  }
  return false;
}

export const maxTile = (tiles: Tile[]) => tiles.reduce((m, t) => Math.max(m, t.value), 0);
