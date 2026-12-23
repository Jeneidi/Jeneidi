// Connect 4 engine: alpha-beta, iterative deepening, incremental line scores. Runs as a Web Worker.
const WIN = 1e6, ORDER = [3, 2, 4, 1, 5, 0, 6], VALUE = [0, 1, 8, 27, 0];
const LINES = [], THROUGH = Array.from({ length: 42 }, () => []);
for (let c = 0; c < 7; c++) for (let r = 0; r < 6; r++) for (const [dc, dr] of [[1, 0], [0, 1], [1, 1], [1, -1]]) {
  if (c + dc * 3 > 6 || r + dr * 3 > 5 || r + dr * 3 < 0) continue;
  const line = [0, 1, 2, 3].map(k => (c + dc * k) * 6 + r + dr * k);
  line.forEach(cell => THROUGH[cell].push(LINES.length));
  LINES.push(line);
}

class Board {
  constructor(moves = []) {
    this.height = new Int8Array(7); this.count = 0; this.score = 0; this.won = null;
    this.mine = [new Int8Array(LINES.length), new Int8Array(LINES.length)];
    moves.forEach((c, i) => { this.won = this.put(c, i % 2); });
  }
  worth(l) { const a = this.mine[0][l], b = this.mine[1][l]; return a && b ? 0 : VALUE[a] - VALUE[b]; }
  change(cell, side, by) {
    let four = null;
    for (const l of THROUGH[cell]) {
      this.score -= this.worth(l);
      this.mine[side][l] += by;
      this.score += this.worth(l);
      if (this.mine[side][l] === 4) four = LINES[l];
    }
    return four;
  }
  put(c, side) { this.count++; return this.change(c * 6 + this.height[c]++, side, 1); }
  undo(c, side) { this.count--; this.change(c * 6 + --this.height[c], side, -1); }
}

function think(moves, ms) {
  const stop = Date.now() + ms, side = moves.length % 2;
  let nodes = 0, best = null;
  const search = (b, side, depth, ply, alpha, beta) => {
    if (!(++nodes & 1023) && Date.now() > stop) throw "time";
    if (b.count === 42) return 0;
    if (!depth) return side ? -b.score : b.score;
    for (const c of ORDER) {
      if (b.height[c] > 5) continue;
      const v = b.put(c, side) ? WIN - ply : -search(b, 1 - side, depth - 1, ply + 1, -beta, -alpha);
      b.undo(c, side);
      if (v > alpha) alpha = v;
      if (alpha >= beta) break;
    }
    return alpha;
  };
  for (let depth = 1; depth <= 42 - moves.length; depth++) {
    const b = new Board(moves), scores = Array(7).fill(null);
    try {
      for (const c of ORDER) if (b.height[c] < 6) {
        scores[c] = b.put(c, side) ? WIN : -search(b, 1 - side, depth - 1, 1, -Infinity, Infinity);
        b.undo(c, side);
      }
    } catch (e) { if (e !== "time") throw e; break; }
    const column = ORDER.filter(c => scores[c] !== null).reduce((a, c) => scores[c] > scores[a] ? c : a);
    best = { column, scores, depth };
    if (Math.abs(scores[column]) > WIN / 2) break;
  }
  return { ...best, nodes };
}

if (typeof WorkerGlobalScope !== "undefined") onmessage = e => postMessage({ id: e.data.id, ...think(e.data.moves, e.data.ms) });
if (typeof module !== "undefined") module.exports = { Board, think };
