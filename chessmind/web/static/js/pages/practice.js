// Praticar: a game table. Set it up (alone or against a bot you tune), then play with the board as the hero.
import { h, append, toggle, tiles, icon } from '../dom.js';
import { api } from '../api.js';
import { Board } from '../board.js';
import { evalBar } from '../evalbar.js';
import { guard } from '../ui.js';
import { GRADES, wait } from '../format.js';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
const KEY = 'cm-practice';
const key4 = (fen) => fen.split(' ').slice(0, 4).join(' ');
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };

// the strength scale is told in pieces: the bigger the piece, the stronger the bot
const LEVELS = [
  { name: 'Iniciante', elo: 1320, pc: 'wp', note: 'Erra com frequência' },
  { name: 'Intermediário', elo: 1600, pc: 'wn', note: 'Joga o básico bem' },
  { name: 'Avançado', elo: 1900, pc: 'wb', note: 'Poucos deslizes' },
  { name: 'Mestre', elo: 2400, pc: 'wr', note: 'Pune qualquer erro' },
  { name: 'Máximo', elo: 3190, pc: 'wq', note: 'Força total do motor' }];
const nearest = (elo) => LEVELS.reduce((a, l) => (Math.abs(l.elo - elo) < Math.abs(a.elo - elo) ? l : a));
export const levelName = (elo) => nearest(elo).name;

export async function render() {
  const saved = load();
  const prefs = { mode: saved.mode || 'solo', color: saved.color || 'white', elo: saved.elo || 1600, opening: saved.opening || '',
    grade: saved.grade !== false, eval: !!saved.eval };
  const idx = await api.get('/api/learn/index');
  const board = new Board(h('div'), { coords: true, interactive: false });
  const bar = evalBar();
  const tally = {};
  let hist = [{ fen: START, san: null, uci: null }];
  let cursor = 0, over = false, token = 0, book = null, myColor = 'white', phase = 'lobby';

  const bot = () => prefs.mode === 'bot';
  const save = () => localStorage.setItem(KEY, JSON.stringify(prefs));
  const fen = () => hist[cursor].fen;
  const turn = () => fen().split(' ')[1];
  const botSide = () => (myColor === 'white' ? 'b' : 'w');

  // ---- the table: a strip above and below the board names who sits where and whose turn it is
  const mkStrip = () => {
    const chip = h('span', { class: 'side' }), name = h('b'), meta = h('span', { class: 'seatnote' }), mark = h('span', { class: 'turn', title: 'É a vez deste lado' });
    return { el: h('div', { class: 'strip' }, chip, name, meta, mark), chip, name, meta, mark };
  };
  const topStrip = mkStrip(), bottomStrip = mkStrip();
  const stage = h('div', { class: 'stage noeval' }, bar, board.host);
  bar.hidden = true;

  function seats() {
    const bottomIsWhite = !board.opts.flipped;
    const seat = (strip, white) => {
      const mine = !bot() || (white === (myColor === 'white'));
      strip.chip.className = 'side ' + (white ? 'w' : 'b');
      strip.name.textContent = !bot() ? (white ? 'Brancas' : 'Pretas') : mine ? 'Você' : 'Bot';
      strip.meta.textContent = bot() && !mine ? `Elo ${prefs.elo} · ${levelName(prefs.elo)}` : '';
      strip.mark.hidden = phase !== 'game' || over || turn() !== (white ? 'w' : 'b');
      strip.el.classList.toggle('thinking', !strip.mark.hidden && bot() && !mine);
    };
    seat(bottomStrip, bottomIsWhite); seat(topStrip, !bottomIsWhite);
  }

  const feedback = h('div', { class: 'feedback', role: 'status' });
  const say = (kind, strong, span) => {
    feedback.className = 'feedback ' + kind; feedback.textContent = '';
    if (strong) append(feedback, [h('strong', {}, strong), span ? h('span', {}, span) : null]);
  };

  const list = h('div', { class: 'moveline pairs' });
  function drawList() {
    list.textContent = '';
    let row = null;
    hist.slice(1).forEach((m, n) => {
      if (n % 2 === 0) { row = h('div', { class: 'mrow' }, h('span', { class: 'num' }, String(n / 2 + 1))); list.append(row); }
      const b = h('button', { type: 'button', class: 'mv' + (n + 1 === cursor ? ' on' : '') }, m.san);
      b.addEventListener('click', () => { if (bot() || over) return; cursor = n + 1; show(); });
      row.append(b);
    });
    list.children[Math.floor((cursor - 1) / 2)]?.scrollIntoView({ block: 'nearest' });
    list.classList.toggle('empty', hist.length === 1);
  }

  async function refreshEval() {
    const on = prefs.eval && phase === 'game';
    bar.hidden = !on; stage.classList.toggle('noeval', !on);
    if (!on) return;
    const mine = token;
    const r = await api.post('/api/practice/eval', { fen: fen() }).catch(() => null);
    if (!r || mine !== token) return;
    bar.set(r.pawns, board.opts.flipped, (r.pawns > 0 ? '+' : '') + r.pawns.toFixed(1));
  }

  const undo = h('button', { class: 'btn', type: 'button' }, 'Desfazer');
  const flip = h('button', { class: 'btn', type: 'button' }, 'Virar');
  const hintBtn = h('button', { class: 'btn', type: 'button' }, 'Dica');
  const resign = h('button', { class: 'btn', type: 'button' }, 'Desistir');

  function show(animate = true) {
    const m = hist[cursor];
    board.setPosition(m.fen, { animate, moves: m.uci && animate ? [[m.uci.slice(0, 2), m.uci.slice(2, 4)]] : [] });
    m.uci ? board.setLastMove(m.uci.slice(0, 2), m.uci.slice(2, 4)) : board.setLastMove(null);
    board.setArrows([]);
    const mineToMove = !bot() || turn() === (myColor === 'white' ? 'w' : 'b');
    board.setInteractive(phase === 'game' && !over && mineToMove, bot() ? (myColor === 'white' ? 'w' : 'b') : 'both');
    undo.disabled = cursor === 0;
    hintBtn.hidden = !bot(); resign.hidden = !bot();
    seats(); drawList(); refreshEval();
  }

  // ---- game flow
  function finish(info, mover) {
    over = true;
    board.setInteractive(false);
    const you = !bot() || mover === (myColor === 'white' ? 'w' : 'b');
    if (info.checkmate) board.checkmate(mover);
    let head, text, kind = 'info';
    if (info.checkmate) { head = 'Xeque-mate'; text = `${mover === 'w' ? 'As brancas' : 'As pretas'} venceram${bot() ? (you ? '. Parabéns!' : '. Veja onde a partida virou e tente de novo.') : '.'}`; kind = bot() ? (you ? 'good' : 'bad') : 'info'; }
    else if (info.stalemate) { head = 'Afogamento'; text = 'O rei não tem lances e não está em xeque: empate.'; }
    else { head = 'Empate'; text = info.insufficient ? 'Material insuficiente para dar mate.' : 'A partida terminou em empate.'; }
    say(kind, head, text + recap());
    seats(); drawSide();
  }

  async function commit(uci) {
    const r = await guard(() => api.apply(fen(), uci));
    if (!r) return null;
    hist = hist.slice(0, cursor + 1).concat({ fen: r.fen, san: r.san, uci: r.uci });
    cursor = hist.length - 1;
    return r;
  }

  async function onMove({ uci }) {
    if (over) return false;
    const mine = token;
    const mover = turn();
    const r = await commit(uci);
    if (!r || mine !== token) return false;
    board.setPosition(r.fen, { moves: [[uci.slice(0, 2), uci.slice(2, 4)]] });
    board.setLastMove(uci.slice(0, 2), uci.slice(2, 4)); board.setArrows([]);
    say(r.check && !r.checkmate ? 'info' : '', r.check && !r.checkmate ? 'Xeque.' : '');
    drawList(); undo.disabled = false; seats();
    const gp = prefs.grade ? gradeMove(hist[cursor - 1].fen, uci, mine) : null;
    if (r.over || r.checkmate || r.stalemate) { finish(r, mover); return true; }
    const g = bot() ? await gp : null;
    if (mine !== token) return true;
    if (g) await wait(['brilliant', 'great', 'mistake', 'blunder'].includes(g.label) ? 1300 : 600);
    if (mine !== token) return true;
    if (bot()) { board.setInteractive(false); await botMove(mine); } else { seats(); refreshEval(); }
    return true;
  }

  /** Grades the move just played, like the game review: badge on the board and a line of explanation. */
  async function gradeMove(fenBefore, uci, mine) {
    const g = await api.post('/api/practice/grade', { fen: fenBefore, uci }).catch(() => null);
    if (!g || mine !== token) return null;
    tally[g.label] = (tally[g.label] || 0) + 1;
    if (over) return g;
    board.showBadge(g.to, g.label, { celebrate: true });
    const good = ['brilliant', 'great', 'best', 'excellent', 'good'].includes(g.label);
    say(g.label === 'brilliant' || g.label === 'great' ? 'good' : good ? '' : 'bad',
      GRADES[g.label].label + (g.label === 'brilliant' ? '! Um sacrifício que o motor aprova.' : g.label === 'great' ? '! Era o único lance que mantinha a vantagem.' : ''),
      ['best', 'brilliant', 'great'].includes(g.label) ? '' : `O melhor era ${g.best_san}.`);
    return g;
  }

  const recap = () => {
    if (!prefs.grade) return '';
    const parts = ['brilliant', 'great', 'mistake', 'blunder'].filter((k) => tally[k]).map((k) => `${tally[k]} ${GRADES[k].label.toLowerCase()}${tally[k] > 1 && k !== 'brilliant' && k !== 'great' ? 's' : ''}`);
    return parts.length ? ' Seus lances: ' + parts.join(', ') + '.' : '';
  };

  /** The chosen opening while both sides keep to it, the engine (at the chosen strength) otherwise. */
  async function botMove(mine) {
    seats();
    const f = fen();
    let uci = null, fromBook = false;
    if (book) {
      const at = hist.length - 1;
      if (at < book.length - 1 && key4(book[at].fen) === key4(f)) { uci = book[at + 1].uci; fromBook = true; }
      else book = null;
    }
    await wait(fromBook ? 450 : 250);
    if (mine !== token) return;
    if (!uci) {
      const rep = await guard(() => api.post('/api/practice/reply', { fen: f, elo: prefs.elo }));
      if (!rep || mine !== token) { show(false); return; }
      uci = rep.uci;
    }
    const mover = turn();
    const r = await commit(uci);
    if (!r || mine !== token) return;
    board.setPosition(r.fen, { moves: [[uci.slice(0, 2), uci.slice(2, 4)]] });
    board.setLastMove(uci.slice(0, 2), uci.slice(2, 4));
    drawList();
    if (r.over || r.checkmate || r.stalemate) return finish(r, mover);
    say(r.check ? 'info' : '', r.check ? 'Xeque.' : '', '');
    show(false);
  }

  async function start() {
    token++;
    for (const k of Object.keys(tally)) delete tally[k];
    over = false; hist = [{ fen: START, san: null, uci: null }]; cursor = 0; book = null; phase = 'game';
    say('', '');
    save();
    myColor = prefs.color === 'random' ? (Math.random() < 0.5 ? 'white' : 'black') : prefs.color;
    board.opts.onMove = onMove;
    board.setFlipped(bot() ? myColor === 'black' : false);
    if (bot() && prefs.opening) {
      const o = await guard(() => api.get('/api/learn/opening/' + prefs.opening));
      if (o) { book = o.frames; say('info', o.name, 'O bot joga esta abertura enquanto você seguir os lances do livro.'); }
    }
    drawSide(); show(false);
    if (bot() && botSide() === 'w') { board.setInteractive(false); await botMove(token); }
  }

  function backToLobby() {
    token++; phase = 'lobby'; over = false;
    hist = [{ fen: START, san: null, uci: null }]; cursor = 0;
    board.setFlipped(false); say('', '');
    drawSide(); show(false); board.setInteractive(false);
  }

  // ---- side panel: the lobby (set up) or the game (play)
  const optionToggles = () => h('div', { class: 'opts' },
    toggle({ label: 'Avaliar meus lances', hint: 'Brilhante, Ótimo, Erro, Gafe… a cada lance.', checked: prefs.grade, onChange: (v) => { prefs.grade = v; save(); } }),
    toggle({ label: 'Barra de avaliação', hint: 'O Stockfish mostra quem está melhor.', checked: prefs.eval, onChange: (v) => { prefs.eval = v; save(); refreshEval(); } }));

  function lobby() {
    const modeTiles = tiles({ label: 'Modo', value: prefs.mode, cls: 'two', options: [
      { value: 'solo', label: 'Jogar sozinho', note: 'Você move os dois lados', icon: icon('wk') },
      { value: 'bot', label: 'Contra o bot', note: 'Escolha força e abertura', icon: icon('bn') }],
    onChange: (v) => { prefs.mode = v; save(); drawSide(); show(false); } });
    const parts = [h('h2', {}, 'Montar a partida'), modeTiles];
    if (!bot()) {
      parts.push(h('p', { class: 'read' }, 'Teste ideias, ensaie uma abertura ou analise uma posição. Clique num lance da lista para voltar a ele e continuar dali.'), optionToggles());
    } else {
      const colorTiles = tiles({ label: 'Sua cor', value: prefs.color, cls: 'three', options: [
        { value: 'white', label: 'Brancas', icon: icon('wk') }, { value: 'black', label: 'Pretas', icon: icon('bk') }, { value: 'random', label: 'Sorteio', icon: h('span', { class: 'pcicon duo' }, icon('wk'), icon('bk')) }],
      onChange: (v) => { prefs.color = v; colorTiles.set(v); fillOpenings(); save(); } });
      const dial = h('input', { type: 'range', min: 1320, max: 3190, step: 10, value: prefs.elo, 'aria-label': 'Elo do bot' });
      const eloLabel = h('output', {});
      const levelTiles = tiles({ label: 'Força do bot', value: nearest(prefs.elo).name, cls: 'five', options: LEVELS.map((l) => ({ value: l.name, label: l.name, note: l.note, icon: icon(l.pc) })),
        onChange: (name) => { prefs.elo = LEVELS.find((l) => l.name === name).elo; syncElo(); } });
      const syncElo = () => { dial.value = prefs.elo; eloLabel.textContent = `Elo ${prefs.elo}`; levelTiles.set(nearest(prefs.elo).name); save(); };
      dial.addEventListener('input', () => { prefs.elo = +dial.value; syncElo(); });
      syncElo();
      const sel = h('select', { class: 'field', 'aria-label': 'Abertura do bot' });
      const fillOpenings = () => {
        const botIs = prefs.color === 'white' ? 'black' : prefs.color === 'black' ? 'white' : null;      // the bot plays the opening's side
        sel.textContent = '';
        sel.append(h('option', { value: '' }, 'Livre (o bot escolhe)'));
        for (const o of idx.openings.filter((x) => !botIs || x.side === botIs)) sel.append(h('option', { value: o.id, selected: o.id === prefs.opening }, `${o.name} (${o.side === 'white' ? 'brancas' : 'pretas'})`));
        if (![...sel.options].some((o) => o.value === prefs.opening)) prefs.opening = '';
      };
      sel.addEventListener('change', () => { prefs.opening = sel.value; save(); });
      fillOpenings();
      parts.push(
        h('div', { class: 'fieldset' }, h('h4', {}, 'Sua cor'), colorTiles),
        h('div', { class: 'fieldset' }, h('h4', {}, 'Força do bot'), levelTiles, h('div', { class: 'eloline' }, dial, eloLabel)),
        h('div', { class: 'fieldset' }, h('h4', {}, 'Abertura do bot'), sel,
          h('p', { class: 'faint' }, 'O bot segue a abertura enquanto você seguir o livro. Com “Sorteio”, vale a que combinar com a cor sorteada.')),
        optionToggles());
    }
    const go = h('button', { class: 'btn primary go', type: 'button' }, 'Começar partida');
    go.addEventListener('click', start);
    parts.push(go);
    return parts;
  }

  function game() {
    const head = h('header', { class: 'pr-head' },
      h('h2', {}, bot() ? 'Contra o bot' : 'Jogando sozinho'),
      h('p', { class: 'meta' }, bot() ? `Elo ${prefs.elo} · você de ${myColor === 'white' ? 'brancas' : 'pretas'}${prefs.opening ? ' · ' + (idx.openings.find((o) => o.id === prefs.opening)?.name || '') : ''}` : 'Mova as peças dos dois lados'));
    const tools = h('div', { class: 'tools' }, undo, flip, hintBtn, resign);
    const again = h('button', { class: 'btn primary', type: 'button' }, 'Jogar de novo');
    const change = h('button', { class: 'btn', type: 'button' }, 'Mudar configurações');
    again.addEventListener('click', start); change.addEventListener('click', backToLobby);
    const foot = over ? h('div', { class: 'tools endrow' }, again, change) : h('div', { class: 'tools' }, change);
    return [head, feedback, list, tools, h('details', { class: 'more' }, h('summary', {}, 'Opções da partida'), optionToggles()), foot];
  }

  function drawSide() {
    side.textContent = '';
    side.classList.toggle('lobby', phase === 'lobby');
    append(side, phase === 'lobby' ? lobby() : game());
    seats();
  }

  undo.addEventListener('click', () => {
    if (cursor === 0) return;
    token++; over = false; say('', '');
    cursor -= 1;
    if (bot()) while (cursor > 0 && turn() !== (myColor === 'white' ? 'w' : 'b')) cursor -= 1;
    hist = hist.slice(0, cursor + 1);
    drawSide(); show(false);
  });
  flip.addEventListener('click', () => { board.setFlipped(!board.opts.flipped); seats(); });
  hintBtn.addEventListener('click', async () => {
    if (over || turn() !== (myColor === 'white' ? 'w' : 'b')) return;
    const r = await guard(() => api.post('/api/practice/reply', { fen: fen() }));
    if (r) { board.setArrows([{ from: r.uci.slice(0, 2), to: r.uci.slice(2, 4), color: 'green' }]); say('info', 'Dica', `O motor jogaria ${r.san}.`); }
  });
  resign.addEventListener('click', () => { token++; over = true; board.setInteractive(false); say('bad', 'Você desistiu.', 'Comece outra partida quando quiser.'); drawSide(); });

  const side = h('aside', { class: 'pr-side' });
  const el = h('section', { class: 'pr' }, h('div', { class: 'pr-table' }, topStrip.el, stage, bottomStrip.el), side);
  board.opts.onMove = onMove;
  drawSide(); show(false);
  return { el, title: 'Praticar', destroy() { token++; board.destroy(); } };
}
