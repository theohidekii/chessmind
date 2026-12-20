// Aprender: lessons, the opening library and a short glossary.
import { h, append } from '../dom.js';
import { api } from '../api.js';
import { Board, miniBoard } from '../board.js';
import { guard } from '../ui.js';
import { SIDE, wait } from '../format.js';

const KEY = 'cm-learn';
const progress = {
  read() { try { return JSON.parse(localStorage.getItem(KEY)) || { lessons: {}, openings: {} }; } catch { return { lessons: {}, openings: {} }; } },
  mark(kind, id) { const p = this.read(); p[kind][id] = (p[kind][id] || 0) + 1; localStorage.setItem(KEY, JSON.stringify(p)); },
};

/** **bold** and *italic* only; everything else stays plain text. */
export function rich(text) {
  const out = [];
  const re = /\*\*(.+?)\*\*|\*(.+?)\*/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    out.push(m[1] ? h('strong', {}, m[1]) : h('em', {}, m[2]));
    last = re.lastIndex;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

const SQ = /(?<![\w.-])([a-h][1-8])(?![\w-])/g;
const SENTENCE = /(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ*])/;

/** Turns square names ("e4") inside rich nodes into buttons that flash the square on the board. */
function withRefs(nodes, onRef) {
  const split = (str) => {
    const out = []; let last = 0, m;
    SQ.lastIndex = 0;
    while ((m = SQ.exec(str))) {
      if (m.index > last) out.push(str.slice(last, m.index));
      const sq = m[1];
      const b = h('button', { type: 'button', class: 'sqref', title: 'Mostrar no tabuleiro' }, sq);
      b.addEventListener('click', () => onRef(sq));
      b.addEventListener('mouseenter', () => onRef(sq));
      out.push(b); last = SQ.lastIndex;
    }
    if (last < str.length) out.push(str.slice(last));
    return out;
  };
  return nodes.flatMap((n) => {
    if (typeof n === 'string') return split(n);
    const t = n.textContent; n.textContent = ''; n.append(...split(t)); return [n];
  });
}

/** Short paragraphs (two sentences at most); the first one is the lead. Square names become clickable. */
export function prose(text, onRef) {
  const sentences = (text || '').split(SENTENCE).filter(Boolean);
  const groups = [];
  for (let i = 0; i < sentences.length; i += 2) groups.push(sentences.slice(i, i + 2).join(' '));
  return groups.map((g, i) => {
    const nodes = rich(g);
    return h('p', { class: i === 0 ? 'lead' : '', style: { '--i': i } }, onRef ? withRefs(nodes, onRef) : nodes);
  });
}

/** Play/pause for a list of frames: `step()` advances, `atEnd()` says it is over, `restart()` rewinds. */
function autoplay({ step, atEnd, restart }) {
  const b = h('button', { class: 'btn', type: 'button' }, 'Reproduzir');
  let timer = null;
  const stop = () => { clearInterval(timer); timer = null; b.textContent = 'Reproduzir'; };
  b.addEventListener('click', () => {
    if (timer) return stop();
    if (atEnd()) restart();
    b.textContent = 'Pausar';
    timer = setInterval(() => (atEnd() ? stop() : step()), 1600);
  });
  b.stop = stop;
  return b;
}

const KIND = { show: ['Observe', 'look'], explore: ['Explore', 'play'], try: ['Sua vez', 'try'], play: ['Jogue', 'try'], line: ['Acompanhe', 'look'] };
const norm = (s) => ({ from: s.slice(0, 2), to: s.slice(2, 4) });
const toArrows = (list = []) => list.map(([f, t, c]) => ({ from: f, to: t, color: c }));

export async function render(params = []) {
  if (params[0] === 'licao' && params[1]) return lessonPage(params[1]);
  if (params[0] === 'abertura' && params[1]) return openingPage(params[1]);
  return home();
}

// ================= home =================
async function home() {
  const idx = await api.get('/api/learn/index');
  const done = progress.read();
  let filter = 'all';

  const trackEls = idx.tracks.map((t) => {
    const finished = t.lessons.filter((l) => done.lessons[l.id]).length;
    const list = h('ol', { class: 'hop' }, t.lessons.map((l, i) => h('li', { class: done.lessons[l.id] ? 'done' : '', style: { '--off': (i % 2) * 22 + 'px' } },
      h('a', { href: `#/aprender/licao/${l.id}` }, h('span', { class: 'dot' }), h('span', { class: 'ttl' }, l.title),
        h('span', { class: 'sum' }, l.summary), h('span', { class: 'min' }, `${l.minutes} min`)))));
    return h('section', { class: 'trackrow' },
      h('div', { class: 'cover' }, miniBoard(t.cover, 200)),
      h('div', {}, h('h2', {}, t.title), h('p', { class: 'blurb read' }, t.blurb),
        h('div', { class: 'meta' }, h('span', { class: 'chip ' + (t.level === 'Iniciante' ? 'mata' : 'gold') }, t.level),
          h('span', { class: 'faint' }, `${finished} de ${t.lessons.length} lições feitas`)), list));
  });

  const all = idx.tracks.flatMap((t) => t.lessons);
  const doneCount = all.filter((l) => done.lessons[l.id]).length;
  const cont = all.find((l) => !done.lessons[l.id]);
  const summary = h('div', { class: 'learnprog' },
    h('div', {}, h('b', {}, `${doneCount} de ${all.length} lições`), h('progress', { max: all.length, value: doneCount, 'aria-label': 'Lições concluídas' })),
    cont ? h('a', { class: 'btn primary', href: '#/aprender/licao/' + cont.id }, (doneCount ? 'Continuar: ' : 'Começar: ') + cont.title)
      : h('span', { class: 'chip mata' }, 'Todas as lições concluídas'));

  const grid = h('div', { class: 'openings' });
  const filt = h('div', { class: 'chips' });
  function drawOpenings() {
    grid.textContent = '';
    filt.textContent = '';
    for (const [v, label] of [['all', 'Todas'], ['white', 'Para brancas'], ['black', 'Para pretas']]) {
      const b = h('button', { class: 'chip', type: 'button', 'aria-pressed': String(filter === v) }, label);
      b.addEventListener('click', () => { filter = v; drawOpenings(); });
      filt.append(b);
    }
    for (const o of idx.openings.filter((x) => filter === 'all' || x.side === filter)) {
      grid.append(h('a', { class: 'opening', href: `#/aprender/abertura/${o.id}` },
        miniBoard(o.fen, 112, o.side === 'black'),
        h('div', {}, h('b', {}, o.name), h('span', { class: 'faint' }, `${SIDE[o.side]}, ${o.eco}`),
          done.openings[o.id] ? h('span', { class: 'chip mata' }, 'Treinada') : null)));
    }
  }
  drawOpenings();

  const glossary = h('dl', { class: 'glossary' }, idx.glossary.map((g) => [h('dt', {}, g.term), h('dd', {}, g.text)]));
  const el = h('div', { class: 'learn' },
    h('header', { class: 'learnhead' }, h('h1', {}, 'Aprender'),
      h('p', { class: 'read' }, 'Comece pelos primeiros passos ou vá direto à abertura que você quer jogar. Cada lição é curta e você joga no tabuleiro.'), summary),
    trackEls,
    h('section', { class: 'libhead' }, h('h2', {}, 'Biblioteca de aberturas'),
      h('p', { class: 'read' }, 'Cada abertura tem a ideia, os planos para os dois lados, os erros mais comuns, uma armadilha e um treino em que você joga a abertura contra o livro.'),
      filt, grid),
    h('section', { class: 'gloss' }, h('details', {}, h('summary', {}, 'Glossário (' + idx.glossary.length + ' termos)'), glossary)));
  return { el, title: 'Aprender', destroy() {} };
}

// ================= lesson player =================
async function lessonPage(id) {
  const lesson = await api.get('/api/learn/lesson/' + id);
  const board = new Board(h('div'), { coords: true, interactive: false });
  const steps = lesson.steps;
  let i = 0, token = 0, solved = false, wrongCount = 0, state = null, flashTimer = null;
  const tally = { wrong: 0, hints: 0 };

  let stopLine = () => {}, lineNav = null;
  const title = h('div', { class: 'big' });
  const statusLine = h('div', { class: 'statusline' }, h('span', { class: 'sq' }), title);
  const dots = h('ol', { class: 'stepdots', 'aria-label': 'Passos da lição' }, steps.map((_, k) => h('li', { 'aria-label': 'Passo ' + (k + 1) })));
  const tag = h('div', { class: 'steptag' });
  const text = h('div', { class: 'read lessontext' });
  const feedback = h('div', { class: 'feedback', role: 'status' });
  const extra = h('div', { class: 'lineboxwrap' });
  const back = h('button', { class: 'btn', type: 'button' }, 'Voltar');
  const hint = h('button', { class: 'btn', type: 'button' }, 'Dica');
  const reveal = h('button', { class: 'btn', type: 'button' }, 'Mostrar resposta');
  const reset = h('button', { class: 'btn', type: 'button' }, 'Recomeçar');
  const next = h('button', { class: 'btn primary', type: 'button' }, 'Continuar');

  function say(kind, strong, span) {
    feedback.className = 'feedback ' + kind;
    feedback.textContent = '';
    if (strong) append(feedback, [h('strong', {}, strong), span ? h('span', {}, rich(span)) : null]);
  }

  /** Hovering or clicking a square name in the text lights that square up. */
  function flash(sq) {
    clearTimeout(flashTimer);
    board.setMarks({ ...(steps[i].marks || {}), [sq]: 'good' });
    flashTimer = setTimeout(() => board.setMarks(steps[i].marks || {}), 1600);
  }

  async function go(n) {
    const mine = ++token;
    stopLine(); stopLine = () => {}; lineNav = null;
    i = n; solved = false; wrongCount = 0; state = null;
    const s = steps[i];
    [...dots.children].forEach((d, k) => { d.className = k < i ? 'past' : k === i ? 'now' : ''; });
    title.textContent = s.title || lesson.title;
    const [label, tone] = KIND[s.kind] || KIND.show;
    tag.textContent = '';
    append(tag, [h('span', { class: 'kind ' + tone }, label), h('span', { class: 'faint' }, `Passo ${i + 1} de ${steps.length}`)]);
    text.textContent = '';
    append(text, prose(s.text || '', flash));
    say('', '');
    extra.textContent = '';
    for (const b of [hint, reveal, reset]) b.hidden = true;
    back.disabled = i === 0;
    next.disabled = false;
    next.textContent = i === steps.length - 1 ? (lesson.next ? 'Próxima lição' : 'Concluir') : 'Continuar';
    board.setInteractive(false);
    board.setArrows(toArrows(s.arrows)); board.setMarks(s.marks || {}); board.setLastMove(null);
    board.setFlipped(!!s.flip);
    if (s.kind === 'line') return setupLine(s);
    board.setPosition(s.fen, { animate: false });
    if (s.kind === 'explore') {
      reset.hidden = false;
      board.setInteractive(true, 'both');
      board.opts.onMove = async ({ uci }) => {
        const r = await guard(() => api.apply(board.fen, uci));
        if (!r || mine !== token) return false;
        board.setPosition(r.fen, { moves: [[uci.slice(0, 2), uci.slice(2, 4)]] });
        board.setLastMove(uci.slice(0, 2), uci.slice(2, 4));
        if (r.checkmate) { say('good', 'Xeque-mate.', ''); board.checkmate(r.fen.split(' ')[1] === 'w' ? 'b' : 'w'); }
        else if (r.check) say('info', 'Xeque.', '');
        else say('', '');
        return true;
      };
    } else if (s.kind === 'try') {
      hint.hidden = reveal.hidden = false;
      next.disabled = true;
      board.setInteractive(true, s.fen.split(' ')[1]);
      board.opts.onMove = (mv) => attempt(s, mv, mine);
    } else if (s.kind === 'play') {
      reset.hidden = false;
      next.disabled = true;
      board.setInteractive(true, s.fen.split(' ')[1]);
      state = { moves: 0, over: false };
      board.opts.onMove = (mv) => playMove(s, mv, mine);
    }
  }

  async function attempt(s, { from, to, uci }, mine) {
    if (solved) return false;
    if (!s.answers.includes(uci)) {
      wrongCount++; tally.wrong++;
      board.setMarks({ [to]: 'bad' }); setTimeout(() => board.setMarks({}), 700);
      say('bad', 'Esse não é o lance.', s.wrong_by[from + to] || s.wrong);
      if (wrongCount >= 2) reveal.classList.add('pulse');
      return false;
    }
    const r = await guard(() => api.apply(board.fen, uci));
    if (!r || mine !== token) return false;
    solved = true;
    board.setPosition(r.fen, { moves: [[from, to]] });
    board.setLastMove(from, to);
    board.setInteractive(false);
    say('good', 'Isso.', s.ok);
    if (s.brilliant) board.showBadge(to, 'brilliant', { celebrate: true });
    hint.hidden = reveal.hidden = true;
    if (s.reply) {
      await wait(550);
      if (mine !== token) return true;
      const rr = await guard(() => api.apply(r.fen, s.reply));
      if (rr) { board.setPosition(rr.fen, { moves: [[s.reply.slice(0, 2), s.reply.slice(2, 4)]] }); board.setLastMove(s.reply.slice(0, 2), s.reply.slice(2, 4)); }
    }
    next.disabled = false; next.focus();
    return true;
  }

  async function playMove(s, { from, to, uci }, mine) {
    if (state.over) return false;
    const r = await guard(() => api.apply(board.fen, uci));
    if (!r || mine !== token) return false;
    board.setPosition(r.fen, { moves: [[from, to]] });
    board.setLastMove(from, to);
    state.moves++;
    if (s.goal === 'promote' && uci.length === 5) return win(s);
    if (r.checkmate) return s.goal === 'mate' ? win(s) : lose(s, 'A partida acabou.');
    if (r.over) return lose(s, r.stalemate ? 'Afogamento: o rei adversário ficou sem lances e a partida empatou.' : 'A partida terminou em empate.');
    board.lock(true);
    await wait(350);
    const rep = await guard(() => api.post('/api/practice/reply', { fen: r.fen, elo: s.elo }));
    board.lock(false);
    if (!rep || mine !== token) return true;
    board.setPosition(rep.fen, { moves: [[rep.uci.slice(0, 2), rep.uci.slice(2, 4)]] });
    board.setLastMove(rep.uci.slice(0, 2), rep.uci.slice(2, 4));
    if (rep.checkmate || rep.over) return lose(s, 'A partida terminou.');
    if (state.moves >= 60) return lose(s, 'Muitos lances: tente ser mais direto.');
    return true;
  }
  function win(s) { state.over = true; solved = true; board.setInteractive(false); say('good', 'Conseguiu.', s.ok); next.disabled = false; next.focus(); return true; }
  function lose(s, why) { state.over = true; board.setInteractive(false); say('bad', why, s.fail); reset.hidden = false; return true; }

  // ----- a line to step through -----
  function setupLine(s) {
    let k = 0;
    const list = h('div', { class: 'moveline' });
    const note = h('p', { class: 'read linenote' });
    const prev = h('button', { class: 'btn', type: 'button', 'aria-label': 'Lance anterior' }, '‹');
    const forth = h('button', { class: 'btn', type: 'button', 'aria-label': 'Próximo lance' }, '›');
    const draw = () => {
      const f = s.frames[k];
      board.setPosition(f.fen, { animate: true, moves: f.uci ? [[f.uci.slice(0, 2), f.uci.slice(2, 4)]] : [] });
      f.uci ? board.setLastMove(f.uci.slice(0, 2), f.uci.slice(2, 4)) : board.setLastMove(null);
      note.textContent = '';
      append(note, prose(s.comments[k - 1] || (k === 0 ? 'Posição inicial. Use as setas para avançar.' : ''), flash));
      [...list.children].forEach((c, n) => c.classList.toggle('on', n === k - 1));
      prev.disabled = k === 0; forth.disabled = k === s.frames.length - 1;
    };
    const play = autoplay({ step: () => { k++; draw(); }, atEnd: () => k >= s.frames.length - 1, restart: () => { k = 0; draw(); } });
    stopLine = play.stop;
    s.frames.slice(1).forEach((f, n) => {
      const b = h('button', { type: 'button', class: 'mv' }, (n % 2 === 0 ? Math.floor(n / 2) + 1 + '. ' : '') + f.san);
      b.addEventListener('click', () => { k = n + 1; draw(); });
      list.append(b);
    });
    prev.addEventListener('click', () => { if (k > 0) { k--; draw(); } });
    forth.addEventListener('click', () => { if (k < s.frames.length - 1) { k++; draw(); } });
    extra.append(h('div', { class: 'lineboxbar' }, prev, forth, play), list, note);
    lineNav = { prev, forth };
    board.setPosition(s.frames[0].fen, { animate: false });
    draw();
  }

  hint.addEventListener('click', () => { tally.hints++; const s = steps[i]; say('info', 'Dica', s.hint || 'Olhe as peças soltas e os xeques.'); });
  reveal.addEventListener('click', async () => {
    const s = steps[i];
    const u = s.answers[0];
    board.setArrows([{ from: u.slice(0, 2), to: u.slice(2, 4), color: 'green' }]);
    say('info', 'A resposta está marcada no tabuleiro.', 'Faça o lance para continuar.');
  });
  reset.addEventListener('click', () => go(i));
  back.addEventListener('click', () => i > 0 && go(i - 1));
  next.addEventListener('click', () => {
    if (i < steps.length - 1) return go(i + 1);
    progress.mark('lessons', lesson.id);
    complete();
  });

  /** End of the lesson: a short recap instead of jumping straight to the next one. */
  function complete() {
    token++; stopLine(); title.textContent = lesson.title;
    board.setInteractive(false); board.setArrows([]); board.setMarks({});
    const again = h('button', { class: 'btn', type: 'button' }, 'Refazer a lição');
    again.addEventListener('click', () => { sheet.replaceChildren(...sheetParts); go(0); });
    const hs = tally.hints, ws = tally.wrong;
    sheet.replaceChildren(h('section', { class: 'complete' },
      h('div', { class: 'seal', 'aria-hidden': 'true' }),
      h('h3', {}, 'Lição concluída'), h('p', { class: 'read lead' }, lesson.title),
      h('div', { class: 'statrow' }, h('div', {}, h('b', {}, String(steps.length)), h('span', {}, 'passos')),
        h('div', {}, h('b', {}, String(ws)), h('span', {}, ws === 1 ? 'tentativa errada' : 'tentativas erradas')),
        h('div', {}, h('b', {}, String(hs)), h('span', {}, hs === 1 ? 'dica usada' : 'dicas usadas'))),
      h('p', { class: 'read' }, ws + hs === 0 ? 'Sem tropeços. Siga para a próxima.' : 'Errar faz parte: refazer a lição fixa melhor o que ficou confuso.'),
      h('div', { class: 'tools' }, again, h('a', { class: 'btn', href: '#/aprender' }, 'Todas as lições'),
        lesson.next ? h('a', { class: 'btn primary', href: '#/aprender/licao/' + lesson.next }, 'Próxima lição') : null)));
  }

  const keys = (e) => {
    if (e.target.closest('input,textarea') || e.ctrlKey || e.metaKey || e.altKey) return;
    if (lineNav && e.key === 'ArrowRight') { lineNav.forth.click(); return; }
    if (lineNav && e.key === 'ArrowLeft') { lineNav.prev.click(); return; }
    if (e.key === 'Enter' && !next.disabled && e.target === document.body) { e.preventDefault(); next.click(); }
    if ((e.key === 'h' || e.key === 'H') && !hint.hidden) hint.click();
  };
  window.addEventListener('keydown', keys);

  const sheetParts = [
    h('section', {}, h('a', { class: 'crumb', href: '#/aprender' }, 'Aprender'), h('h3', {}, lesson.title), dots),
    h('section', {}, tag, text, feedback, extra, h('div', { class: 'tools' }, back, hint, reveal, reset, next))];
  const sheet = h('div', { class: 'sheet' }, ...sheetParts);
  const el = h('section', { class: 'split' }, h('div', {}, statusLine, h('div', { class: 'stage noeval' }, board.host)), sheet);
  go(0);
  return { el, title: lesson.title, destroy() { token++; stopLine(); clearTimeout(flashTimer); window.removeEventListener('keydown', keys); board.destroy(); } };
}

// ================= opening =================
async function openingPage(id) {
  const o = await api.get('/api/learn/opening/' + id);
  const board = new Board(h('div'), { coords: true, interactive: false, flipped: o.side === 'black' });
  let frames = o.frames, k = 0, mode = 'line', token = 0;

  const title = h('div', { class: 'big' }, o.name);
  const statusLine = h('div', { class: 'statusline' }, h('span', { class: 'sq' }), title,
    h('span', { class: 'chip cobalt', style: { marginLeft: 'auto' } }, `${SIDE[o.side]} · ${o.eco}`.replace(' · ', ', ')));
  const list = h('div', { class: 'moveline' });
  const note = h('p', { class: 'read linenote' });
  const feedback = h('div', { class: 'feedback', role: 'status' });
  const prev = h('button', { class: 'btn', type: 'button', 'aria-label': 'Lance anterior' }, '‹');
  const forth = h('button', { class: 'btn', type: 'button', 'aria-label': 'Próximo lance' }, '›');
  const play = autoplay({ step: () => { k++; draw(); }, atEnd: () => k >= frames.length - 1, restart: () => { k = 0; draw(false); } });
  const train = h('button', { class: 'btn primary', type: 'button' }, 'Treinar esta abertura');
  const trapBtn = h('button', { class: 'btn', type: 'button' }, 'Ver a armadilha');
  const lineBtn = h('button', { class: 'btn', type: 'button' }, 'Linha principal');
  lineBtn.hidden = true;

  let flashTimer = null;
  function flash(sq) {
    clearTimeout(flashTimer);
    board.setMarks({ [sq]: 'good' });
    flashTimer = setTimeout(() => board.setMarks({}), 1600);
  }
  const say = (kind, strong, span) => { feedback.className = 'feedback ' + kind; feedback.textContent = ''; if (strong) append(feedback, [h('strong', {}, strong), span ? h('span', {}, span) : null]); };
  const mv = (f) => f.uci && [[f.uci.slice(0, 2), f.uci.slice(2, 4)]];

  function drawList() {
    list.textContent = '';
    frames.slice(1).forEach((f, n) => {
      const b = h('button', { type: 'button', class: 'mv' }, (n % 2 === 0 ? Math.floor(n / 2) + 1 + '. ' : '') + f.san);
      b.addEventListener('click', () => { if (mode === 'train') return; k = n + 1; draw(); });
      list.append(b);
    });
  }
  function draw(animate = true) {
    const f = frames[k];
    board.setPosition(f.fen, { animate, moves: f.uci && animate ? mv(f) : [] });
    f.uci ? board.setLastMove(f.uci.slice(0, 2), f.uci.slice(2, 4)) : board.setLastMove(null);
    if (mode !== 'train') {
      note.textContent = '';
      append(note, prose(mode === 'trap' ? (k === frames.length - 1 ? o.trap.text : '') : (o.comments[k - 1] || 'Posição inicial. Use as setas para avançar.'), flash));
    }
    [...list.children].forEach((c, n) => c.classList.toggle('on', n === k - 1));
    prev.disabled = k === 0 || mode === 'train'; forth.disabled = k === frames.length - 1 || mode === 'train';
  }

  function setMode(m) {
    mode = m; token++; k = 0; play.stop();
    frames = m === 'trap' ? o.trap.frames : o.frames;
    board.setInteractive(false);
    train.textContent = m === 'train' ? 'Parar treino' : 'Treinar esta abertura';
    lineBtn.hidden = m === 'line';
    say('', '');
    drawList();
    draw(false);
    if (m === 'train') startTraining();
  }

  async function startTraining() {
    const mine = token;
    const mySide = o.side === 'white' ? 'w' : 'b';
    note.textContent = '';
    say('info', 'Jogue a abertura.', `Você joga com as ${o.side === 'white' ? 'brancas' : 'pretas'}. O livro responde.`);
    const botMoves = async () => {
      while (k < frames.length - 1 && frames[k].fen.split(' ')[1] !== mySide) {
        await wait(450);
        if (mine !== token) return;
        k++; draw();
        list.children[k - 1]?.classList.add('on');
      }
      if (k >= frames.length - 1) return finished();
      board.setInteractive(true, mySide);
    };
    board.opts.onMove = async ({ from, to, uci }) => {
      if (mine !== token) return false;
      const want = frames[k + 1];
      if (uci !== want.uci) {
        board.setMarks({ [to]: 'bad' }); setTimeout(() => board.setMarks({}), 700);
        say('bad', 'Fora do livro.', `Na linha principal, o lance é ${want.san}.${o.comments[k] ? ' ' + o.comments[k].replace(/\*/g, '') : ''}`);
        return false;
      }
      k++;
      board.setPosition(want.fen, { moves: mv(want) });
      board.setLastMove(from, to);
      board.setInteractive(false);
      say('good', 'No livro.', o.comments[k - 1] ? o.comments[k - 1].replace(/\*/g, '') : '');
      botMoves();
      return true;
    };
    board.setPosition(frames[0].fen, { animate: false });
    botMoves();
  }
  function finished() {
    board.setInteractive(false);
    progress.mark('openings', o.id);
    say('good', 'Linha completa.', 'Você jogou a abertura inteira de memória. Treine de novo para fixar.');
  }

  prev.addEventListener('click', () => { if (k > 0) { k--; draw(); } });
  forth.addEventListener('click', () => { if (k < frames.length - 1) { k++; draw(); } });
  train.addEventListener('click', () => setMode(mode === 'train' ? 'line' : 'train'));
  trapBtn.addEventListener('click', () => setMode('trap'));
  lineBtn.addEventListener('click', () => setMode('line'));
  trapBtn.hidden = !o.trap;
  const keys = (e) => { if (mode === 'train' || e.target.closest('input,textarea')) return; if (e.key === 'ArrowLeft') prev.click(); if (e.key === 'ArrowRight') forth.click(); };
  window.addEventListener('keydown', keys);

  const plan = (who, t) => h('div', { class: 'plan' }, h('h4', {}, who), h('div', { class: 'read' }, prose(t, flash)));
  const el = h('section', { class: 'split' }, h('div', {}, statusLine, h('div', { class: 'stage noeval' }, board.host)),
    h('div', { class: 'sheet' },
      h('section', {}, h('a', { class: 'crumb', href: '#/aprender' }, 'Aprender'), h('h3', {}, o.name), h('div', { class: 'read' }, prose(o.idea, flash))),
      h('section', {}, h('div', { class: 'lineboxbar' }, prev, forth, play, h('span', { class: 'faint' }, 'ou use as setas do teclado')), list, note, feedback,
        h('div', { class: 'tools' }, train, trapBtn, lineBtn)),
      h('section', { class: 'plans' }, h('h4', {}, 'Planos'), ...Object.entries(o.plans).map(([w, t]) => plan(w, t))),
      h('section', {}, h('h4', {}, 'Erros comuns'), h('ul', { class: 'read bullets' }, o.mistakes.map((m) => h('li', {}, m))))));
  drawList(); draw(false);
  return { el, title: o.name, destroy() { token++; play.stop(); clearTimeout(flashTimer); window.removeEventListener('keydown', keys); board.destroy(); } };
}
