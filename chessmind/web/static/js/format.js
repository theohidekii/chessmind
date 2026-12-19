// Evaluation and grade formatting shared by the pages.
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
