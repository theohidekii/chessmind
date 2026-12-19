// Partidas: your saved games, statistics, and a replay with every move graded.
import { h, append } from '../dom.js';
import { api } from '../api.js';
import { Board } from '../board.js';
import { guard, infoDialog } from '../ui.js';
import { GRADES, OUTCOMES, plural } from '../format.js';

const NS = 'http://www.w3.org/2000/svg';
const svg = (tag, attrs = {}, ...kids) => {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  for (const kid of kids) n.append(kid);
  return n;
};
const pct = (n, d) => (d ? Math.round((100 * n) / d) + '%' : '—');

export async function render(params = []) {
  return params[0] ? replay(params[0]) : home();
}

// ---------- accuracy over time ----------
function trendChart(points) {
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

function table(rows, head) {
  return h('table', { class: 'tbl' }, h('thead', {}, h('tr', {}, head.map((t) => h('th', {}, t)))),
    h('tbody', {}, rows.map((r) => h('tr', {}, r.map((c) => h('td', {}, c))))));
}

async function home() {
  const { games, stats } = await api.get('/api/games');
  if (!games.length) {
    return { title: 'Partidas', destroy() {}, el: h('div', { class: 'learn' },
      h('header', { class: 'learnhead' }, h('h1', {}, 'Partidas'),
        h('p', { class: 'read' }, 'Ainda não há partidas salvas. Quando o Coach ou o piloto automático acompanhar uma partida até o fim, ela aparece aqui com a análise de cada lance.'),
        h('a', { class: 'btn primary', href: '#/jogar' }, 'Ir para Jogar'))) };
  }
  const t = stats.total;
  const cell = (n, label) => h('div', {}, h('b', {}, String(n)), h('span', {}, label));
  const rows = games.map((g) => {
    const o = OUTCOMES[g.outcome];
    return h('a', { class: 'gamerow', href: '#/partidas/' + g.id },
      h('span', { class: 'when' }, g.when),
      h('span', { class: 'who' }, g.opponent?.name || 'Adversário desconhecido', g.opponent?.rating ? h('span', { class: 'faint' }, ' ' + g.opponent.rating) : null),
      h('span', { class: 'opn' }, g.opening || ''),
      h('span', { class: 'acc' }, g.accuracy == null ? '—' : g.accuracy + '%'),
      o ? h('span', { class: 'chip ' + o.tone }, o.label) : h('span', { class: 'chip' }, 'Sem resultado'));
  });
  const el = h('div', { class: 'learn' },
    h('header', { class: 'learnhead' }, h('h1', {}, 'Partidas'),
      h('p', { class: 'read' }, `${plural(t.games, 'partida salva', 'partidas salvas')}. Abra uma para rever cada lance com a nota do motor.`)),
    h('section', { class: 'gsum' },
      h('div', { class: 'statrow wide' }, cell(t.win, 'vitórias'), cell(t.draw, 'empates'), cell(t.loss, 'derrotas'),
        cell(t.accuracy == null ? '—' : t.accuracy + '%', 'precisão média')),
      stats.trend.length > 1 ? h('div', {}, h('h4', {}, 'Precisão por partida'), trendChart(stats.trend)) : null,
      h('p', { class: 'read' }, `Nos lances que você jogou: ${plural(stats.errors.inaccuracy, 'imprecisão', 'imprecisões')}, ${plural(stats.errors.mistake, 'erro', 'erros')} e ${plural(stats.errors.blunder, 'gafe', 'gafes')}.`)),
    h('section', { class: 'gamelist' }, h('h2', {}, 'Todas as partidas'), rows),
    h('section', { class: 'gtables' },
      h('div', {}, h('h4', {}, 'Por adversário'), table(stats.opponents.slice(0, 8).map((r) => [r.name + (r.rating ? ' (' + r.rating + ')' : ''), `${r.win}-${r.draw}-${r.loss}`, r.accuracy == null ? '—' : r.accuracy + '%']), ['Adversário', 'V-E-D', 'Precisão'])),
      h('div', {}, h('h4', {}, 'Por abertura'), table(stats.openings.slice(0, 8).map((r) => [r.name, pct(r.win, r.games), r.accuracy == null ? '—' : r.accuracy + '%']), ['Abertura', 'Vitórias', 'Precisão']))));
  return { el, title: 'Partidas', destroy() {} };
}

// ---------- replay ----------
async function replay(id) {
  const g = await api.get('/api/games/' + id);
  const s = g.summary;
  const board = new Board(h('div'), { coords: true, interactive: false, flipped: s.user_color === 'black' });
  const frames = g.frames || [];
  let k = frames.length ? 0 : -1;

  const list = h('div', { class: 'moveline graded' });
  const detail = h('div', { class: 'gdetail' });
  const prev = h('button', { class: 'btn', type: 'button', 'aria-label': 'Lance anterior' }, '‹');
  const forth = h('button', { class: 'btn', type: 'button', 'aria-label': 'Próximo lance' }, '›');
  const title = h('div', { class: 'big' }, s.opponent?.name ? 'Contra ' + s.opponent.name : 'Partida');
  const o = OUTCOMES[s.outcome];

  function draw() {
    const f = frames[k];
    board.setPosition(f.fen, { animate: true, moves: f.uci ? [[f.uci.slice(0, 2), f.uci.slice(2, 4)]] : [] });
    f.uci ? board.setLastMove(f.uci.slice(0, 2), f.uci.slice(2, 4)) : board.setLastMove(null);
    [...list.children].forEach((c, n) => c.classList.toggle('on', n === k - 1));
    list.children[k - 1]?.scrollIntoView({ block: 'nearest' });
    prev.disabled = k === 0; forth.disabled = k === frames.length - 1;
    showGrade(f.grade);
  }

  function showGrade(m) {
    detail.textContent = '';
    board.setArrows([]);
    if (!m) { detail.append(h('p', { class: 'faint' }, k === 0 ? 'Use as setas para percorrer a partida.' : 'Lance do adversário.')); return; }
    const gr = GRADES[m.label];
    append(detail, [h('div', { class: 'gline' }, h('span', { class: 'chip ' + gr.tone }, gr.label), h('b', {}, m.number + ' ' + m.san)),
      m.label === 'best' ? h('p', { class: 'read' }, 'Foi o melhor lance da posição.') :
        h('p', { class: 'read' }, `O melhor era ${m.best_san}, que valia ${m.ev_best > 0 ? '+' : ''}${m.ev_best.toFixed(2)}. Você jogou ${m.san} (${m.ev_played > 0 ? '+' : ''}${m.ev_played.toFixed(2)}).`)]);
    if (m.label !== 'best' && m.best_san) {
      const exp = h('button', { class: 'btn', type: 'button' }, 'Explicar');
      exp.addEventListener('click', async () => {
        exp.disabled = true;
        const r = await guard(() => api.post('/api/explain', { fen: m.fen_before, best_san: m.best_san, line: (m.line || [])[0], eval: String(m.ev_best), played_san: m.san, label: m.label, loss: m.loss }));
        exp.disabled = false;
        if (r) infoDialog({ title: 'Por que ' + m.best_san + '?', body: r.text });
      });
      detail.append(exp);
    }
  }

  frames.slice(1).forEach((f, n) => {
    const b = h('button', { type: 'button', class: 'mv' + (f.grade ? ' g-' + f.grade.label : '') }, (n % 2 === 0 ? Math.floor(n / 2) + 1 + '. ' : '') + f.san);
    b.addEventListener('click', () => { k = n + 1; draw(); });
    list.append(b);
  });
  prev.addEventListener('click', () => { if (k > 0) { k--; draw(); } });
  forth.addEventListener('click', () => { if (k < frames.length - 1) { k++; draw(); } });
  const keys = (e) => { if (e.key === 'ArrowLeft') prev.click(); if (e.key === 'ArrowRight') forth.click(); };
  window.addEventListener('keydown', keys);

  const worst = (s.worst || []).map((m) => {
    const at = frames.findIndex((f) => f.grade && f.grade.fen_before === m.fen_before);
    const b = h('button', { class: 'btn', type: 'button' }, `${m.number} ${m.san} (${GRADES[m.label].label.toLowerCase()})`);
    b.addEventListener('click', () => { if (at > 0) { k = at; draw(); } });
    return b;
  });
  const el = h('section', { class: 'split' }, h('div', {}, h('div', { class: 'statusline' }, h('span', { class: 'sq' }), title,
      o ? h('span', { class: 'chip ' + o.tone, style: { marginLeft: 'auto' } }, o.label) : null), h('div', { class: 'stage noeval' }, board.host)),
    h('div', { class: 'sheet' },
      h('section', {}, h('a', { class: 'crumb', href: '#/partidas' }, 'Partidas'), h('h3', {}, g.when + (s.opening ? ', ' + s.opening : '')),
        h('div', { class: 'statrow' }, h('div', {}, h('b', {}, s.accuracy == null ? '—' : s.accuracy + '%'), h('span', {}, 'precisão')),
          h('div', {}, h('b', {}, String(s.moves)), h('span', {}, 'seus lances')),
          h('div', {}, h('b', {}, String((s.counts?.mistake || 0) + (s.counts?.blunder || 0))), h('span', {}, 'erros e gafes')))),
      frames.length ? h('section', {}, h('div', { class: 'lineboxbar' }, prev, forth), list, detail) :
        h('section', {}, h('p', { class: 'faint' }, 'Esta partida não tem o registro completo dos lances, só a análise dos seus.')),
      worst.length ? h('section', {}, h('h4', {}, 'Momentos críticos'), h('div', { class: 'tools', style: { marginTop: 0 } }, worst)) : null));
  if (frames.length) draw(); else board.setPosition('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', { animate: false });
  return { el, title: 'Partida', destroy() { window.removeEventListener('keydown', keys); board.destroy(); } };
}
