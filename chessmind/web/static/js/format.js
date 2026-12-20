// Evaluation and grade formatting, plus small constants shared by the pages.
export const wait = (ms) => new Promise((r) => setTimeout(r, ms));
export const SIDE = { white: 'Brancas', black: 'Pretas' };
export function parseEval(text) {
  const t = String(text ?? '').trim();
  if (t === 'TB+') return { pawns: 10, label: 'Vitória', kind: 'pos', mate: false, tb: true };
  if (t === 'TB-') return { pawns: -10, label: 'Derrota', kind: 'neg', mate: false, tb: true };
  if (t === 'TB=') return { pawns: 0, label: 'Empate', kind: 'zero', mate: false, tb: true };
  if (t.startsWith('#')) {
    const n = parseInt(t.slice(1), 10);
    return { pawns: n > 0 ? 10 : -10, label: 'Mate em ' + Math.abs(n), kind: n > 0 ? 'pos' : 'neg', mate: true };
  }
  const v = parseFloat(t);
  if (Number.isNaN(v)) return { pawns: 0, label: '—', kind: 'zero', mate: false };
  return { pawns: v, label: (v > 0 ? '+' : '') + v.toFixed(2), kind: v > 0.3 ? 'pos' : v < -0.3 ? 'neg' : 'zero', mate: false };
}

/** Short label for the narrow evaluation bar: +0.4, M3, TB+ */
export function shortLabel(e) {
  if (e.mate) return 'M' + e.label.split(' ').pop();
  if (e.tb) return e.pawns > 0 ? 'TB+' : e.pawns < 0 ? 'TB−' : 'TB=';
  return (e.pawns > 0 ? '+' : '') + e.pawns.toFixed(1);
}

/** Share of the bar that belongs to the side with the advantage (0..1, logistic like the engine's own scale). */
export function frac(pawns) { return 1 / (1 + Math.exp(-pawns / 1.6)); }

export const GRADES = {
  brilliant: { label: 'Brilhante', tone: 'teal' },
  great: { label: 'Ótimo', tone: 'cobalt' },
  best: { label: 'Melhor', tone: 'mata' },
  excellent: { label: 'Excelente', tone: 'mata' },
  good: { label: 'Bom', tone: 'cobalt' },
  inaccuracy: { label: 'Imprecisão', tone: 'gold' },
  mistake: { label: 'Erro', tone: 'urucum' },
  blunder: { label: 'Gafe', tone: 'urucum' },
};

export const OUTCOMES = {
  win: { label: 'Vitória', tone: 'mata' },
  loss: { label: 'Derrota', tone: 'urucum' },
  draw: { label: 'Empate', tone: 'gold' },
};

export function plural(n, one, many) { return `${n} ${n === 1 ? one : many}`; }

export function sideName(turn) { return turn === 'w' ? 'brancas' : 'pretas'; }

/** The mark drawn on the board for a graded move, and the words of the callout that announces it. */
export const BADGES = {
  brilliant: { color: '#139a94', glyph: '!!', say: 'Brilhante!', big: true },
  great: { color: '#4a82d4', glyph: '!', say: 'Ótimo!', big: true },
  best: { color: '#2c8a5b', glyph: '★', say: 'Melhor lance' },
  excellent: { color: '#4aa56e', glyph: '✓', say: 'Excelente' },
  good: { color: '#86b255', glyph: '✓', say: 'Bom' },
  inaccuracy: { color: '#e0a81a', glyph: '?!', say: 'Imprecisão' },
  mistake: { color: '#e8892b', glyph: '?', say: 'Erro', big: true },
  blunder: { color: '#c8402b', glyph: '??', say: 'Gafe', big: true },
};
