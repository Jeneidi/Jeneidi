// node docs/engine.test.js
const assert = require("assert"), { Board, think } = require("./engine.js");
assert(new Board([0, 1, 0, 1, 0, 1, 0]).won && new Board([0, 0, 1, 1, 2, 2, 3]).won && !new Board([0, 0, 1, 1, 2, 2]).won);
assert(new Board([0, 1, 1, 2, 2, 3, 2, 3, 3, 6, 3]).won, "diagonal");
assert.equal(think([0, 6, 1, 6, 2, 5], 200).column, 3, "takes the win");
assert.equal(think([0, 6, 1, 6, 2], 200).column, 3, "blocks");
const b = new Board([3, 3, 2]); b.put(4, 1); b.undo(4, 1);
assert.deepEqual([b.score, b.count, [...b.height]], [new Board([3, 3, 2]).score, 3, [0, 0, 1, 2, 0, 0, 0]], "undo");
let seed = 1, wins = 0; const rnd = n => (seed = seed * 48271 % 2147483647) % n;
for (let g = 0; g < 40; g++) {
  const m = [];
  while (true) {
    const open = [0, 1, 2, 3, 4, 5, 6].filter(c => new Board(m).height[c] < 6);
    m.push(m.length % 2 ? think(m, 15).column : open[rnd(open.length)]);
    if (new Board(m).won) { wins += m.length % 2 === 0; break; }
    if (m.length === 42) break;
  }
}
assert.equal(wins, 40);
const t = think([3], 700);
console.log(`ok: tactics, undo, 40/40 against random play, first reply ${t.nodes.toLocaleString()} positions at depth ${t.depth}`);
