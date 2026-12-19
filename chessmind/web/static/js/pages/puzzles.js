// Puzzles: tactics from the built-in pack, plus your own mistakes.
import { h, append, segmented } from '../dom.js';
import { api } from '../api.js';
import { Board } from '../board.js';
import { guard, toast } from '../ui.js';
import { plural } from '../format.js';

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export async function render() {
  const cat = await api.get('/api/puzzles/catalogue');
  const board = new Board(h('div'), { coords: true, interactive: false });
  let mode = 'mix', theme = null, level = null;
  let p = null;                                   // current puzzle
  let step = 0, tries = 1, hints = 0, finished = false, busy = false;
  const seen = [];

  const instruction = h('div', { class: 'big' }, 'Carregando…');
  const meter = h('span', { class: 'meter', 'aria-label': '' });
  const statusLine = h('div', { class: 'statusline' }, h('span', { class: 'sq' }), instruction, meter);
  const feedback = h('div', { class: 'feedback', role: 'status' });
  const themesBox = h('div', { class: 'chips' });
  const hintBtn = h('button', { class: 'btn', type: 'button' }, 'Dica');
  const solBtn = h('button', { class: 'btn', type: 'button' }, 'Ver solução');
  const nextBtn = h('button', { class: 'btn primary', type: 'button' }, 'Próximo puzzle');
  const statsBox = h('div', { class: 'statrow' });
  const pickers = h('div', { class: 'pickers' });

  // ---------- filters ----------
  const modeSeg = segmented({
    label: 'Tipo de treino', value: mode,
    options: [{ value: 'mix', label: 'Variado' }, { value: 'theme', label: 'Por tema' },
      { value: 'review', label: 'Rever' }, { value: 'mistakes', label: `Meus erros${cat.mistakes ? ' (' + cat.mistakes + ')' : ''}` }],
    onChange: (v) => { mode = v; modeSeg.set(v); theme = v === 'theme' ? theme : null; drawPickers(); load(); },
  });

  function drawPickers() {
    pickers.textContent = '';
    if (mode === 'theme') {
      append(pickers, [h('div', { class: 'chips' }, cat.themes.map((t) => {
        const b = h('button', { class: 'chip', type: 'button', 'aria-pressed': String(theme === t.id) }, `${t.label} ${t.count}`);
        b.addEventListener('click', () => { theme = theme === t.id ? null : t.id; drawPickers(); load(); });
        return b;
      }))]);
    }
    if (mode === 'mix' || mode === 'theme') {
      const lv = h('div', { class: 'optrow' }, h('span', { class: 'muted' }, 'Dificuldade'),
        segmented({ label: 'Dificuldade', value: level ?? 0,
          options: [{ value: 0, label: 'Todas' }, ...cat.levels.map((l) => ({ value: l.level, label: String(l.level) }))],
          onChange: (v) => { level = v || null; drawPickers(); load(); } }));
      pickers.append(lv);
    }
  }

  function drawStats(stats) {
    statsBox.textContent = '';
    const cell = (n, label) => h('div', {}, h('b', {}, String(n)), h('span', {}, label));
    append(statsBox, [cell(stats.streak, 'em sequência'), cell(stats.today, 'resolvidos hoje'),
      cell(stats.attempts ? Math.round((100 * stats.solved) / stats.attempts) + '%' : '—', 'de acerto de primeira')]);
  }

  // ---------- one puzzle ----------
  function say(kind, text, extra) {
    feedback.className = 'feedback ' + kind;
    feedback.textContent = '';
    append(feedback, [h('strong', {}, text), extra ? h('span', {}, extra) : null]);
  }

  function showLevel() {
    meter.textContent = '';
    if (!p || !p.level) { meter.hidden = true; return; }
    meter.hidden = false;
    meter.setAttribute('aria-label', 'Dificuldade ' + p.level + ' de 5');
    for (let i = 1; i <= 5; i++) meter.append(h('i', { class: i <= p.level ? 'on' : '' }));
  }

  async function load() {
    busy = true;
    board.setInteractive(false);
    board.setArrows([]); board.setMarks({}); board.setLastMove(null);
    say('', 'Procurando um puzzle…');
    solBtn.disabled = hintBtn.disabled = true;
    nextBtn.hidden = true;
    themesBox.textContent = '';
    try {
      const q = new URLSearchParams({ mode: mode === 'theme' ? 'mix' : mode, exclude: seen.slice(-8).join(',') });
      if (mode === 'theme' && theme) q.set('theme', theme);
      if (level && mode !== 'mistakes') q.set('level', level);
      p = await api.get('/api/puzzles/next?' + q);
    } catch (e) {
      p = null;
      instruction.textContent = 'Nada por aqui';
      say('info', e.message);
      busy = false;
      return;
    }
    seen.push(p.id);
    el.dataset.puzzle = p.id;
    el.dataset.state = 'loading';
    step = 0; tries = 1; hints = 0; finished = false;
    const solver = p.to_move;
    board.setFlipped(solver === 'b');
    instruction.textContent = `Vez das ${solver === 'w' ? 'brancas' : 'pretas'}`;
    showLevel();
    say('', p.source === 'mistake' ? p.instruction : 'Encontre o melhor lance.',
      p.source === 'mistake' ? '' : `${plural(p.solver_moves, 'lance', 'lances')} para resolver.`);
    if (p.lead) {                                  // show the opponent's last move first, like a real game
      board.setPosition(p.lead.fen, { animate: false });
      await wait(450);
      board.setPosition(p.fen, { animate: true, moves: [[p.lead.move.slice(0, 2), p.lead.move.slice(2, 4)]] });
      board.setLastMove(p.lead.move.slice(0, 2), p.lead.move.slice(2, 4));
    } else {
      board.setPosition(p.fen, { animate: false });
    }
    board.setInteractive(true, solver);
    solBtn.disabled = hintBtn.disabled = false;
    busy = false;
    el.dataset.state = 'ready';
  }

  async function onMove(mv) {
    if (finished || !p || busy) return false;       // one move at a time: a duplicate event must not count twice
    busy = true;
    try { return await handleMove(mv); } finally { busy = false; }
  }

  async function handleMove({ from, to, uci }) {
    const res = await guard(() => api.post('/api/puzzles/check', { id: p.id, step, uci }));
    if (!res) return false;
    if (p.source === 'mistake') return mistakeResult(res, from, to);
    if (!res.correct) {
      tries++;
      board.setMarks({ [to]: 'bad' });
      setTimeout(() => board.setMarks({}), 700);
      say('bad', 'Não foi esse.', 'Tente outro lance.');
      return false;
    }
    board.setMarks({});
    board.setPosition(res.fen_move, { moves: [[from, to]] });
    board.setLastMove(from, to);
    if (res.done) return finish(true, res);
    say('good', 'Isso.', 'Continue.');
    board.lock(true);
    await wait(500);
    const rf = res.reply.slice(0, 2), rt = res.reply.slice(2, 4);
    board.setPosition(res.fen, { moves: [[rf, rt]] });
    board.setLastMove(rf, rt);
    step = res.next_step;
    board.lock(false);
    el.dataset.step = step;
    return true;
  }

  function mistakeResult(res, from, to) {
    board.setPosition(res.fen ?? board.fen, { moves: [[from, to]] });
    finished = true;
    const good = res.correct;
    say(good ? 'good' : 'bad', good ? (res.good ? 'Boa alternativa.' : 'Era esse.') : 'Não foi dessa vez.',
      `O melhor lance era ${res.best_san}. Linha: ${res.line}`);
    board.setArrows(!good ? [{ from: res.best_uci.slice(0, 2), to: res.best_uci.slice(2, 4), color: 'green' }] : []);
    api.post('/api/puzzles/result', { id: p.id, solved: good });
    board.setInteractive(false);
    nextBtn.hidden = false; nextBtn.focus();
    return true;
  }

  async function finish(solved, res) {
    finished = true;
    el.dataset.state = solved ? 'solved' : 'shown';
    board.setInteractive(false);
    const clean = solved && hints === 0 && tries === 1;
    say(solved ? 'good' : 'info', solved ? 'Resolvido.' : 'Aqui está a solução.',
      solved ? (clean ? 'De primeira, sem dica.' : 'Sem pressa: da próxima sai mais rápido.') : '');
    if (p.themes.length) append(themesBox, p.themes.map((t) => h('span', { class: 'chip cobalt' }, t.label)));
    const out = await guard(() => api.post('/api/puzzles/result', { id: p.id, solved, hints, tries }));
    if (out?.stats) drawStats(out.stats);
    nextBtn.hidden = false;
    nextBtn.focus();
    return true;
  }

  hintBtn.addEventListener('click', async () => {
    if (finished || !p) return;
    const r = await guard(() => api.post('/api/puzzles/hint', { id: p.id, step }));
    if (!r) return;
    hints++;
    board.setMarks({ [r.from]: 'hint' });
    say('info', 'Mexa a peça marcada.');
  });

  solBtn.addEventListener('click', async () => {
    if (finished || !p || busy) return;
    busy = true;
    const r = await guard(() => api.post('/api/puzzles/solution', { id: p.id, step }));
    if (!r) { busy = false; return; }
    board.setInteractive(false);
    for (const m of r.moves) {
      board.setPosition(m.fen, { moves: [[m.uci.slice(0, 2), m.uci.slice(2, 4)]] });
      board.setLastMove(m.uci.slice(0, 2), m.uci.slice(2, 4));
      await wait(750);
    }
    busy = false;
    say('info', 'Solução: ' + r.moves.filter((m) => m.solver).map((m) => m.san).join(', '));
    if (p.source === 'mistake') {
      finished = true;
      api.post('/api/puzzles/result', { id: p.id, solved: false });
      nextBtn.hidden = false;
    } else finish(false);
  });

  nextBtn.addEventListener('click', load);
  board.opts.onMove = onMove;

  const stage = h('div', { class: 'stage noeval' }, board.host);
  const panel = h('div', { class: 'sheet' },
    h('section', {}, h('h3', {}, 'Puzzles'), h('div', { style: { marginBottom: '12px' } }, modeSeg), pickers),
    h('section', {}, feedback, themesBox, h('div', { class: 'tools' }, hintBtn, solBtn, nextBtn)),
    h('section', {}, h('h4', {}, 'Seu treino'), statsBox,
      h('p', { class: 'faint', style: { marginTop: '10px', fontSize: 'var(--t-1)' } },
        `${cat.total} puzzles gerados por partidas de motor e verificados pelo Stockfish. Os que você erra voltam depois.`)),
  );
  const el = h('section', { class: 'split' }, h('div', {}, statusLine, stage), panel);
  drawPickers();
  drawStats(cat.stats);
  load();
  return { el, title: 'Puzzles', destroy() { board.destroy(); } };
}
