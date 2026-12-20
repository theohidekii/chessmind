// Perfil > pontos fracos: where and how you lose points in your last 10 games, each one shown on a board.
import { h, append } from '../dom.js';
import { api } from '../api.js';
import { Board } from '../board.js';
import { plural } from '../format.js';

const CAUSE_TONE = { hung: 'urucum', missed_tactic: 'gold', missed_mate: 'ink', threw_away: 'cobalt', positional: 'mata' };

function exampleBoard(ex) {
  const host = h('div', { class: 'mini wk-board', style: { '--mini': '188px' } });
  const board = new Board(host, { coords: false, interactive: false, flipped: ex.fen.split(' ')[1] === 'b' });
  board.setPosition(ex.fen, { animate: false });
  const arrows = [];
  if (ex.best_uci) arrows.push({ from: ex.best_uci.slice(0, 2), to: ex.best_uci.slice(2, 4), color: 'green' });
  if (ex.uci && ex.uci !== ex.best_uci) arrows.push({ from: ex.uci.slice(0, 2), to: ex.uci.slice(2, 4), color: 'red' });
  board.setArrows(arrows);
  return host;
}

// three bars: share of your moves that were mistakes in each phase of the game
function phaseBars(phases) {
  const rows = phases.filter((p) => p.moves);
  const rate = (p) => p.bad / p.moves;
  const top = Math.max(...rows.map(rate), 0.001);
  const worst = rows.length > 1 && rate(rows.reduce((a, b) => (rate(b) > rate(a) ? b : a))) >= 1.4 * (rows.reduce((s, p) => s + rate(p), 0) / rows.length);
  return h('div', { class: 'wk-phases', role: 'list', 'aria-label': 'Erros por fase da partida' }, rows.map((p) => {
    const hot = worst && rate(p) === top;
    return h('div', { class: 'wk-phase' + (hot ? ' hot' : ''), role: 'listitem' },
      h('span', { class: 'wk-phase-name' }, p.label),
      h('span', { class: 'wk-track' }, h('i', { style: { width: Math.max(4, (rate(p) / top) * 100) + '%' } })),
      h('span', { class: 'wk-phase-num' }, `${Math.round(rate(p) * 100)}%`),
      h('span', { class: 'faint wk-phase-sub' }, `${p.bad} em ${p.moves}`));
  }));
}

// one bar split by the kind of mistake
function mixBar(mix) {
  const total = mix.reduce((s, m) => s + m.count, 0);
  if (!total) return null;
  return h('div', { class: 'wk-mix' },
    h('div', { class: 'wk-mixbar', role: 'img', 'aria-label': mix.map((m) => `${m.title}: ${m.count}`).join('; ') },
      mix.map((m) => h('i', { class: 'tone-' + (CAUSE_TONE[m.id] || 'cobalt'), style: { flexGrow: String(m.count) }, title: `${m.title}: ${m.count}` }))),
    h('ul', { class: 'wk-legend' }, mix.map((m) => h('li', {}, h('i', { class: 'tone-' + (CAUSE_TONE[m.id] || 'cobalt') }), `${m.title} `, h('b', {}, String(m.count))))));
}

function card(w, i, top) {
  const stage = h('div', { class: 'wk-stage' });
  const caption = h('p', { class: 'wk-cap' });
  const tabs = h('div', { class: 'wk-tabs', role: 'group', 'aria-label': 'Exemplos' });
  function show(n) {
    const ex = w.examples[n];
    stage.textContent = '';
    stage.append(exampleBoard(ex));
    caption.textContent = '';
    append(caption, [`Lance ${String(ex.number).replace(/\.+$/, '')}: você jogou `, h('b', { class: 'bad' }, ex.san), ', o melhor era ', h('b', { class: 'good' }, ex.best), '. ',
      h('a', { href: '#/partidas/' + ex.game }, 'Ver na partida')]);
    [...tabs.children].forEach((b, k) => b.setAttribute('aria-pressed', String(k === n)));
  }
  if (w.examples.length) {
    w.examples.forEach((_, n) => {
      const b = h('button', { class: 'wk-tab', type: 'button', 'aria-label': 'Exemplo ' + (n + 1) }, String(n + 1));
      b.addEventListener('click', () => show(n));
      tabs.append(b);
    });
    show(0);
  }
  const pips = Math.max(1, Math.round(5 * (w.weight || w.count * 10) / top));
  return h('article', { class: 'wk-card' + (w.examples.length ? '' : ' nobd') },
    w.examples.length ? h('div', { class: 'wk-visual' }, stage, tabs) : null,
    h('div', { class: 'wk-info' },
      h('div', { class: 'wk-head' }, h('h4', {}, w.title),
        h('span', { class: 'meter wk-meter', role: 'img', 'aria-label': `Peso ${pips} de 5` }, [1, 2, 3, 4, 5].map((n) => h('i', { class: n <= pips ? 'on' : '' })))),
      h('p', { class: 'faint' }, w.games ? `${plural(w.count, 'vez', 'vezes')} em ${plural(w.games, 'partida', 'partidas')}` : `${plural(w.count, 'erro', 'erros')}`),
      h('p', { class: 'read' }, w.what),
      w.examples.length ? caption : null,
      h('p', { class: 'read wk-tip' }, h('strong', {}, 'Como melhorar: '), w.tip),
      h('div', { class: 'wk-act' },
        w.lessons.map((l) => h('a', { class: 'btn', href: '#/aprender/licao/' + l.id }, 'Lição: ' + l.title)),
        w.examples.length ? h('a', { class: 'btn primary', href: '#/puzzles', onclick: () => sessionStorage.setItem('cm-puzzle-mode', 'mistakes') }, 'Treinar meus erros') : null)));
}

export function weaknessPanel(data = api.get('/api/weakness')) {
  const body = h('div', { class: 'wk-body' }, h('p', { class: 'faint' }, 'Analisando suas últimas partidas…'));
  const el = h('section', { class: 'weak' }, h('h3', {}, 'Seus pontos fracos'), body);
  data.then((r) => draw(r)).catch(() => el.remove());

  function draw(r) {
    body.textContent = '';
    if (r.moves < 15) { el.remove(); return; }
    const gems = r.brilliant || r.great ? ` E você achou ${plural(r.brilliant, 'lance brilhante', 'lances brilhantes')} e ${plural(r.great, 'ótimo', 'ótimos')}.` : '';
    body.append(h('p', { class: 'read' }, `Nas últimas ${plural(r.games, 'partida', 'partidas')} (${r.moves} lances seus), ${r.bad} foram erros ou gafes.${gems}`));
    body.append(h('div', { class: 'wk-scan' },
      h('div', {}, h('h4', {}, 'Em que fase você erra'), phaseBars(r.phases)),
      r.mix.length ? h('div', {}, h('h4', {}, 'Que tipo de erro'), mixBar(r.mix)) : null));
    if (!r.weaknesses.length) { body.append(h('p', { class: 'read' }, 'Nenhum padrão claro de erro por enquanto. Jogue mais partidas para o retrato ficar mais preciso.')); return; }
    const top = Math.max(...r.weaknesses.map((w) => w.weight || w.count * 10));
    body.append(h('div', { class: 'wk-cards' }, r.weaknesses.map((w, i) => card(w, i, top))));
  }
  return el;
}
