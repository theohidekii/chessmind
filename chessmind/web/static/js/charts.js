// Small shared pieces for the stats pages: the accuracy chart and the plain table.
import { h } from './dom.js';

const NS = 'http://www.w3.org/2000/svg';
const svg = (tag, attrs = {}, ...kids) => {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  for (const kid of kids) n.append(kid);
  return n;
};
export const pct = (n, d) => (d ? Math.round((100 * n) / d) + '%' : '—');

// ---------- accuracy over time ----------
export function trendChart(points) {
  const W = 560, H = 150, pad = { l: 34, r: 10, t: 10, b: 22 };
  const root = svg('svg', { viewBox: `0 0 ${W} ${H}`, class: 'trend', role: 'img',
    'aria-label': `Precisão das últimas ${points.length} partidas, de ${points[0][1]}% a ${points[points.length - 1][1]}%` });
  const x = (i) => pad.l + (points.length === 1 ? (W - pad.l - pad.r) / 2 : (i * (W - pad.l - pad.r)) / (points.length - 1));
  const y = (v) => pad.t + ((100 - v) / 100) * (H - pad.t - pad.b);
  for (const v of [0, 50, 100]) {
    root.append(svg('line', { x1: pad.l, x2: W - pad.r, y1: y(v), y2: y(v), class: 'grid' }));
    const t = svg('text', { x: pad.l - 6, y: y(v) + 4, class: 'tick', 'text-anchor': 'end' }); t.textContent = v;
    root.append(t);
  }
  root.append(svg('polyline', { points: points.map((p, i) => `${x(i)},${y(p[1])}`).join(' '), class: 'line' }));
  points.forEach((p, i) => root.append(svg('circle', { cx: x(i), cy: y(p[1]), r: 4, class: 'pt' }, Object.assign(svg('title'), { textContent: `${p[1]}%` }))));
  return root;
}

export function table(rows, head) {
  return h('table', { class: 'tbl' }, h('thead', {}, h('tr', {}, head.map((t) => h('th', {}, t)))),
    h('tbody', {}, rows.map((r) => h('tr', {}, r.map((c) => h('td', {}, c))))));
}

