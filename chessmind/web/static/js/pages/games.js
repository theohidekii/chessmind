// Partidas: your saved games, statistics, and a replay with every move graded.
import { h, append } from '../dom.js';
import { api } from '../api.js';
import { Board } from '../board.js';
import { guard, infoDialog } from '../ui.js';
import { GRADES, OUTCOMES, plural, parseEval, shortLabel } from '../format.js';
import { evalBar } from '../evalbar.js';
import { chesscomPanel } from './chesscom.js';
import { store } from '../store.js';

export async function render(params = []) {
  return params[0] ? replay(params[0]) : home();
}

async function home() {
  const { games, stats } = await api.get('/api/games');
  if (!games.length) {
    let cc;
    const navigate = () => window.dispatchEvent(new HashChangeEvent('hashchange'));
    return { title: 'Partidas', el: h('div', { class: 'learn' },
      h('header', { class: 'learnhead' }, h('h1', {}, 'Partidas'),
        h('p', { class: 'read' }, 'Ainda não há partidas salvas. Quando o Coach ou o piloto automático acompanhar uma partida até o fim, ela aparece aqui com a análise de cada lance.'),
        h('a', { class: 'btn primary', href: '#/jogar' }, 'Ir para Jogar')), (cc = chesscomPanel(() => navigate())))
      , destroy() { cc.destroy(); } };
  }
  const t = stats.total;
  const rows = games.map((g) => {
    const o = OUTCOMES[g.outcome];
    return h('a', { class: 'gamerow', href: '#/partidas/' + g.id },
      h('span', { class: 'when' }, g.when),
      h('span', { class: 'who' }, g.opponent?.name || 'Adversário desconhecido', g.opponent?.rating ? h('span', { class: 'faint' }, ' ' + g.opponent.rating) : null, g.site ? h('span', { class: 'chip src' }, g.site) : null),
      h('span', { class: 'opn' }, g.opening || ''),
      h('span', { class: 'acc' }, g.accuracy == null ? '—' : g.accuracy + '%'),
      o ? h('span', { class: 'chip ' + o.tone }, o.label) : h('span', { class: 'chip' }, 'Sem resultado'));
  });
  const cc = chesscomPanel(() => window.dispatchEvent(new HashChangeEvent('hashchange')));
  const live = store.state?.running ? h('a', { class: 'livebanner', href: '#/jogar' }, h('span', { class: 'dot' }), 'O coach está acompanhando uma partida ao vivo agora. Abrir em Jogar') : null;
  const el = h('div', { class: 'learn' },
    live,
    h('header', { class: 'learnhead' }, h('h1', {}, 'Partidas'),
      h('p', { class: 'read' }, `${plural(t.games, 'partida salva', 'partidas salvas')}. Abra uma para rever cada lance com a nota do motor.`)),
    cc,
    h('section', { class: 'gamelist' }, h('h2', {}, 'Todas as partidas'), rows));
  return { el, title: 'Partidas', destroy() { cc.destroy(); } };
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
  const bar = evalBar();
  const adv = h('span', { class: 'advantage' });
  let lastEval = '0.00';

  /** The advantage counter: bar + a plain sentence ("Brancas +1.20", "Equilibrado", "Mate em 3 para as pretas"). */
  function showAdvantage(text) {
    if (text) lastEval = text;                 // moves without a saved evaluation keep the previous one
    const e = parseEval(lastEval);
    bar.set(e.mate ? e.pawns : e.pawns, board.opts.flipped, shortLabel(e));
    adv.className = 'advantage ' + (Math.abs(e.pawns) < 0.3 && !e.mate ? 'zero' : e.pawns > 0 ? 'white' : 'black');
    adv.textContent = e.mate ? `${e.label} para as ${e.pawns > 0 ? 'brancas' : 'pretas'}`
      : Math.abs(e.pawns) < 0.3 ? 'Equilibrado' : `${e.pawns > 0 ? 'Brancas' : 'Pretas'} ${e.label.replace(/^[+-]/, '+')}`;
  }
  const o = OUTCOMES[s.outcome];

  /** Back from "try again": the board only listens while a retry is open. */
  function endRetry() {
    board.opts.onMove = null;
    board.setInteractive(false);
    board.setMarks({});
  }

  function draw() {
    endRetry();
    const f = frames[k];
    board.setPosition(f.fen, { animate: true, moves: f.uci ? [[f.uci.slice(0, 2), f.uci.slice(2, 4)]] : [] });
    f.uci ? board.setLastMove(f.uci.slice(0, 2), f.uci.slice(2, 4)) : board.setLastMove(null);
    [...list.children].forEach((c, n) => c.classList.toggle('on', n === k - 1));
    list.children[k - 1]?.scrollIntoView({ block: 'nearest' });
    prev.disabled = k === 0; forth.disabled = k === frames.length - 1;
    showAdvantage(f.eval);
    showGrade(f.grade);
    if (f.grade && f.uci) board.showBadge(f.uci.slice(2, 4), f.grade.label, { celebrate: true });
    if (f.san?.endsWith('#')) board.checkmate(f.fen.split(' ')[1] === 'w' ? 'b' : 'w');
  }

  function showGrade(m) {
    detail.textContent = '';
    board.setArrows([]);
    if (!m) { detail.append(h('p', { class: 'faint' }, k === 0 ? 'Use as setas para percorrer a partida.' : 'Lance do adversário.')); return; }
    const gr = GRADES[m.label];
    const c = m.coach;
    append(detail, [h('div', { class: 'gline' }, h('span', { class: 'chip ' + gr.tone }, gr.label), h('b', {}, m.number + ' ' + m.san)),
      m.label === 'best' ? h('p', { class: 'read' }, 'Foi o melhor lance da posição.') :
        h('p', { class: 'read' }, `O melhor era ${m.best_san}, que valia ${m.ev_best > 0 ? '+' : ''}${m.ev_best.toFixed(2)}. Você jogou ${m.san} (${m.ev_played > 0 ? '+' : ''}${m.ev_played.toFixed(2)}).`)]);
    if (c) {
      append(detail, [h('div', { class: 'coach' }, h('p', { class: 'read' }, c.problem), c.best ? h('p', { class: 'read' }, c.best) : null, h('p', { class: 'faint' }, c.tip))]);
      const again = h('button', { class: 'btn primary', type: 'button' }, 'Tentar de novo');
      again.addEventListener('click', () => retry(m));
      detail.append(again);
    }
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

  /** The position before the mistake, on your move: find something better. The answer stays hidden until asked. */
  function retry(m) {
    const side = m.fen_before.split(' ')[1];
    const say = h('div', { class: 'feedback', role: 'status' }, 'Sua vez: ache um lance melhor que ' + m.san + '.');
    const tell = (tone, ...text) => { say.className = 'feedback ' + tone; say.textContent = text.join(' '); };
    const answer = h('button', { class: 'btn', type: 'button' }, 'Ver resposta');
    const back = h('button', { class: 'btn', type: 'button' }, 'Voltar à partida');
    detail.textContent = '';
    append(detail, [h('p', { class: 'read' }, m.coach.problem), say, h('div', { class: 'tools' }, answer, back)]);
    board.setArrows([]);
    board.setPosition(m.fen_before, { animate: false });
    board.setLastMove(null);
    board.setInteractive(true, side);
    let done = false;
    const finish = () => { done = true; board.setInteractive(false); answer.hidden = true; };
    board.opts.onMove = async ({ from, to, uci }) => {
      if (done) return false;
      const r = await guard(() => api.post('/api/practice/grade', { fen: m.fen_before, uci }));
      if (!r || !say.isConnected) return false;
      if (!['brilliant', 'great', 'best', 'excellent'].includes(r.label)) {
        board.setMarks({ [to]: 'bad' });
        setTimeout(() => board.setMarks({}), 700);
        tell('bad', r.label === 'good' ? 'Bom, mas há um melhor. Tente outra vez.' : 'Ainda não. Tente outro lance.');
        return false;
      }
      const after = await guard(() => api.post('/api/apply', { fen: m.fen_before, uci }));
      if (!after || !say.isConnected) return false;
      board.setPosition(after.fen, { moves: [[from, to]] });
      board.setLastMove(from, to);
      board.showBadge(to, r.label, { celebrate: true });
      finish();
      tell('good', 'Isso.', m.coach.best || '');
      return true;
    };
    answer.addEventListener('click', async () => {
      const line = await guard(() => api.post('/api/line', { fen: m.fen_before, sans: [m.best_san] }));
      const uci = line?.moves?.[0]?.uci;
      if (!uci || !say.isConnected) return;
      board.setPosition(m.fen_before, { animate: false });
      board.setArrows([{ from: uci.slice(0, 2), to: uci.slice(2, 4), color: 'green' }]);
      finish();
      tell('info', m.coach.best || 'O melhor era ' + m.best_san + '.');
    });
    back.addEventListener('click', draw);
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
  const el = h('section', { class: 'split' }, h('div', {}, h('div', { class: 'statusline' }, h('span', { class: 'sq' }), title, adv,
      o ? h('span', { class: 'chip ' + o.tone, style: { marginLeft: 'auto' } }, o.label) : null), h('div', { class: 'stage' }, bar, board.host)),
    h('div', { class: 'sheet' },
      h('section', {}, h('a', { class: 'crumb', href: '#/partidas' }, 'Partidas'), h('h3', {}, g.when + (s.opening ? ', ' + s.opening : '')),
        h('div', { class: 'statrow' }, h('div', {}, h('b', {}, s.accuracy == null ? '—' : s.accuracy + '%'), h('span', {}, 'precisão')),
          h('div', {}, h('b', {}, String(s.moves)), h('span', {}, 'seus lances')),
          h('div', {}, h('b', {}, String((s.counts?.mistake || 0) + (s.counts?.blunder || 0))), h('span', {}, 'erros e gafes')))),
      frames.length ? h('section', {}, h('div', { class: 'lineboxbar' }, prev, forth), list, detail) :
        h('section', {}, h('p', { class: 'faint' }, 'Esta partida não tem o registro completo dos lances, só a análise dos seus.')),
      worst.length ? h('section', {}, h('h4', {}, 'Momentos críticos'), h('div', { class: 'tools', style: { marginTop: 0 } }, worst)) : null));
  showAdvantage('0.00');
  if (frames.length) draw(); else board.setPosition('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', { animate: false });
  return { el, title: 'Partida', destroy() { window.removeEventListener('keydown', keys); board.destroy(); } };
}
