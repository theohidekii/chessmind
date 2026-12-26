// Puzzles: tactics from the built-in pack, plus your own mistakes.
import { h, append, segmented, tiles, icon } from '../dom.js';
import { api } from '../api.js';
import { Board } from '../board.js';
import { guard, toast } from '../ui.js';
import { plural, wait } from '../format.js';


async function play(cat, start, backToLobby) {
  const board = new Board(h('div'), { coords: true, interactive: false });
  let mode = start.mode, theme = start.theme, level = start.level;
  let p = null;                                   // current puzzle
  let step = 0, tries = 1, hints = 0, finished = false, busy = false;
  const seen = [];

  const instruction = h('div', { class: 'big' }, 'Carregando…');
  const meter = h('span', { class: 'meter', 'aria-label': '' });
  const statusLine = h('div', { class: 'statusline' }, h('span', { class: 'sq' }), instruction, meter);
  const feedback = h('div', { class: 'feedback', role: 'status' });
  const themesBox = h('div', { class: 'chips' });
  const explainBox = h('div', { class: 'explain' });
  const hintBtn = h('button', { class: 'btn', type: 'button' }, 'Dica');
  const solBtn = h('button', { class: 'btn', type: 'button' }, 'Ver solução');
  const nextBtn = h('button', { class: 'btn primary', type: 'button' }, 'Próximo puzzle');
  const statsBox = h('p', { class: 'pz-stats' });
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
    const cell = (n, label) => h('span', {}, h('b', {}, String(n)), ' ' + label);
    append(statsBox, [cell(stats.streak, 'em sequência'), cell(stats.today, 'hoje'),
      cell(stats.attempts ? Math.round((100 * stats.solved) / stats.attempts) + '%' : '—', 'de primeira')]);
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
    hintBtn.hidden = solBtn.hidden = false;
    themesBox.textContent = '';
    explainBox.textContent = '';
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
      say('bad', 'Não foi esse.', res.refutation || 'Tente outro lance.');
      return false;
    }
    board.setMarks({});
    board.setPosition(res.fen_move, { moves: [[from, to]] });
    board.setLastMove(from, to);
    board.showBadge(to, 'best');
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
    if (good) board.showBadge(to, 'best');
    say(good ? 'good' : 'bad', good ? (res.good ? 'Boa alternativa.' : 'Era esse.') : 'Não foi dessa vez.',
      `O melhor lance era ${res.best_san}.`);
    board.setArrows(!good ? [{ from: res.best_uci.slice(0, 2), to: res.best_uci.slice(2, 4), color: 'green' }] : []);
    api.post('/api/puzzles/result', { id: p.id, solved: good });
    board.setInteractive(false);
    nextBtn.hidden = false; nextBtn.focus({ preventScroll: true });
    return true;
  }

  /** One idea, then the solution as moves: pick one to see it on the board and read only that sentence. */
  async function showExplanation(ex) {
    explainBox.textContent = '';
    if (!ex) return;
    const mine = p;
    const line = await guard(() => api.post('/api/line', { fen: mine.fen, sans: ex.steps.map((st) => st.san) }));
    if (!line || mine !== p) return;                  // already on another puzzle
    const note = h('p', { class: 'movenote' });
    const row = h('div', { class: 'moveline' });
    const pick = (i, show = true) => {
      [...row.children].forEach((c, n) => c.classList.toggle('on', n === i));
      note.textContent = ex.steps[i].solver ? ex.steps[i].text.replace(/^[^:]+: /, '') : 'Resposta do adversário.';
      if (!show) return;
      const m = line.moves[i];
      board.setPosition(m.fen, { moves: [[m.uci.slice(0, 2), m.uci.slice(2, 4)]] });
      board.setLastMove(m.uci.slice(0, 2), m.uci.slice(2, 4));
    };
    ex.steps.forEach((st, i) => {
      const b = h('button', { type: 'button', class: 'mv' + (st.solver ? ' mine' : '') }, st.san);
      b.addEventListener('click', () => pick(i));
      row.append(b);
    });
    append(explainBox, [h('p', { class: 'idea' }, ex.idea), row, note]);
    pick(0, false);
  }

  async function finish(solved, res, ex) {
    finished = true;
    showExplanation(ex || res?.explanation);
    hintBtn.hidden = solBtn.hidden = true;
    el.dataset.state = solved ? 'solved' : 'shown';
    board.setInteractive(false);
    const clean = solved && hints === 0 && tries === 1;
    say(solved ? 'good' : 'info', solved ? 'Resolvido.' : 'Aqui está a solução.',
      solved ? (clean ? 'De primeira, sem dica.' : 'Sem pressa: da próxima sai mais rápido.') : '');
    if (p.themes.length) append(themesBox, p.themes.map((t) => h('span', { class: 'chip cobalt' }, t.label)));
    const out = await guard(() => api.post('/api/puzzles/result', { id: p.id, solved, hints, tries }));
    if (out?.stats) drawStats(out.stats);
    nextBtn.hidden = false;
    nextBtn.focus({ preventScroll: true });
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
    } else finish(false, null, r.explanation);
  });

  nextBtn.addEventListener('click', load);
  board.opts.onMove = onMove;

  const backBtn = h('button', { class: 'btn quiet', type: 'button' }, 'Voltar ao início');
  backBtn.addEventListener('click', backToLobby);
  const stage = h('div', { class: 'stage noeval' }, board.host);
  // the panel is as tall as the board: the buttons stay put and only the explanation scrolls
  const panel = h('div', { class: 'sheet pz-panel' },
    h('section', {}, h('div', { class: 'phead' }, h('h3', {}, 'Puzzles'), backBtn),
      h('details', { class: 'pz-filters' }, h('summary', {}, 'Tipo de treino e dificuldade'), modeSeg, pickers)),
    h('section', { class: 'pz-main' }, feedback, h('div', { class: 'tools' }, hintBtn, solBtn, nextBtn), explainBox, themesBox),
    h('section', {}, statsBox));
  const el = h('section', { class: 'split pz' }, h('div', {}, statusLine, stage), panel);
  drawPickers();
  drawStats(cat.stats);
  load();
  return { el, destroy() { board.destroy(); } };
}

// ---------- the opening screen: a taste of what is coming, then the choices ----------
const SAMPLE = 'r3k3/8/8/3N4/8/8/PPP5/4K3 w - - 0 1';

export async function render() {
  const cat = await api.get('/api/puzzles/catalogue');
  const asked = sessionStorage.getItem('cm-puzzle-mode');
  sessionStorage.removeItem('cm-puzzle-mode');
  const root = h('div', { class: 'puzzle-root' });
  let current = null;
  const out = { el: root, title: 'Puzzles', destroy() { current?.destroy?.(); } };

  const begin = async (start) => {
    current?.destroy?.();
    current = await play(cat, start, lobby);
    root.textContent = '';
    root.append(current.el);
  };

  function lobby() {
    current?.destroy?.(); current = null;
    const pick = { mode: 'mix', theme: null, level: null };
    const board = new Board(h('div'), { coords: true, interactive: false });
    board.setPosition(SAMPLE, { animate: false });
    board.setArrows([{ from: 'd5', to: 'c7', color: 'gold', width: 15 }, { from: 'c7', to: 'e8', color: 'red', width: 11 }, { from: 'c7', to: 'a8', color: 'red', width: 11 }]);
    setTimeout(() => board.showBadge('c7', 'best'), 400);
    const s = cat.stats;
    const cell = (n, label) => h('div', {}, h('b', {}, String(n)), h('span', {}, label));
    const extra = h('div', { class: 'fieldset' });
    const modes = [
      { value: 'mix', label: 'Variado', note: 'Um pouco de tudo', icon: icon('wn') },
      { value: 'theme', label: 'Por tema', note: 'Garfo, cravada, mate…', icon: icon('wb') },
      { value: 'review', label: 'Rever', note: 'Os que você errou antes', icon: icon('wr') },
      { value: 'mistakes', label: 'Meus erros', note: cat.mistakes ? `${plural(cat.mistakes, 'posição', 'posições')} das suas partidas` : 'Sem partidas analisadas ainda', icon: icon('wq') }];
    const modeTiles = tiles({ label: 'Tipo de treino', value: pick.mode, cls: 'two', options: modes,
      onChange: (v) => { if (v === 'mistakes' && !cat.mistakes) return; pick.mode = v; if (v !== 'theme') pick.theme = null; modeTiles.set(v); drawExtra(); } });
    function drawExtra() {
      extra.textContent = '';
      if (pick.mode === 'theme') {
        append(extra, [h('h4', {}, 'Tema'), h('div', { class: 'chips' }, cat.themes.map((t) => {
          const b = h('button', { class: 'chip', type: 'button', 'aria-pressed': String(pick.theme === t.id) }, `${t.label} ${t.count}`);
          b.addEventListener('click', () => { pick.theme = pick.theme === t.id ? null : t.id; drawExtra(); });
          return b;
        }))]);
      }
      if (pick.mode === 'mix' || pick.mode === 'theme') {
        append(extra, [h('h4', { style: { marginTop: '14px' } }, 'Dificuldade'), segmented({ label: 'Dificuldade', value: pick.level ?? 0,
          options: [{ value: 0, label: 'Todas' }, ...cat.levels.map((l) => ({ value: l.level, label: String(l.level) }))],
          onChange: (v) => { pick.level = v || null; drawExtra(); } })]);
      }
    }
    drawExtra();
    const go = h('button', { class: 'btn primary go', type: 'button' }, 'Começar a treinar');
    go.addEventListener('click', () => begin(pick));
    root.textContent = '';
    root.append(h('section', { class: 'pr' },
      h('div', { class: 'pr-table' }, h('div', { class: 'stage noeval' }, board.host),
        h('p', { class: 'caption' }, 'O cavalo em c7 dá xeque no rei e ataca a torre. É assim que um puzzle começa: ache o lance que decide.')),
      h('aside', { class: 'pr-side lobby' }, h('h2', {}, 'Treino de táticas'),
        h('p', { class: 'read' }, `${cat.total} puzzles verificados pelo Stockfish. Os que você erra voltam depois.`),
        h('div', { class: 'statrow' }, cell(s.streak, 'em sequência'), cell(s.today, 'resolvidos hoje'),
          cell(s.attempts ? Math.round((100 * s.solved) / s.attempts) + '%' : '—', 'de acerto de primeira')),
        modeTiles, extra, go)));
    current = { destroy() { board.destroy(); } };
  }

  if (asked === 'mistakes' && cat.mistakes) await begin({ mode: 'mistakes', theme: null, level: null }); else lobby();
  return out;
}
