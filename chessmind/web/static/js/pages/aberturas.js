// Aberturas: every opening once, its named variations, and practice (with arrows, then from memory).
import { h, append, segmented } from '../dom.js';
import { api } from '../api.js';
import { Board, miniBoard } from '../board.js';
import { SIDE, plural, wait } from '../format.js';
import { openingTabs } from '../subnav.js';

const KEY = 'cm-rep';
const MASTERED = 2;                                   // clean drills in a row to call a line learned

// ---------- progress: per opening, per line (the SAN path), how many clean drills in a row ----------
const store = {
  all() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } },
  of(id) { return this.all()[id] || {}; },
  record(id, path, clean) {
    const all = this.all();
    const mine = all[id] || (all[id] = {});
    mine[path] = clean ? Math.min((mine[path] || 0) + 1, 9) : 0;
    try { localStorage.setItem(KEY, JSON.stringify(all)); } catch { /* private mode: progress just is not kept */ }
  },
};

const leaves = (node, trail = []) => (node.kids.length ? node.kids.flatMap((k) => leaves(k, [...trail, k.san])) : [trail.join(' ')]);
const turnOf = (node) => node.fen.split(' ')[1];
const uci = (s) => [s.slice(0, 2), s.slice(2, 4)];

export async function render(params = []) {
  const [id, tab, n, how] = params;
  if (!id) return home();
  if (tab === 'variacoes') return variationsPage(id);
  if (tab === 'praticar') return practise(id, n === undefined ? null : Number(n), how);
  return (await import('./learn.js')).openingPage(id);
}

// ---------- how far each variation is ----------
const status = (repId, path) => {
  const n = store.of(repId)[path];
  return n >= MASTERED ? ['Dominada', 'mata'] : n === undefined ? ['Não estudada', ''] : ['Praticando', 'gold'];
};
const learned = (o) => o.variations.filter((v) => (store.of(o.rep)[v.path] || 0) >= MASTERED).length;

async function home() {
  const { items, groups } = await api.get('/api/openings');
  const card = (o) => {
    const got = learned(o), total = o.variations.length;
    return h('a', { class: 'opening rep-card', href: `#/aprender/aberturas/${o.id}` }, miniBoard(o.fen, 112, o.side === 'black'),
      h('div', {}, h('b', {}, o.name),
        h('span', { class: 'faint' }, `${o.eco}, ${o.level.toLowerCase()}`),
        h('span', { class: 'rep-prog', role: 'img', 'aria-label': `${got} de ${total} variações dominadas` },
          h('span', { class: 'rep-bar' }, h('i', { style: { width: (100 * got / total) + '%' } })), `${got}/${total} variações`)));
  };
  const el = h('section', { class: 'learn rep-home' },
    h('header', { class: 'learnhead' }, h('h1', {}, 'Aberturas'),
      h('p', { class: 'read' }, 'Cada abertura tem três partes: entender a ideia, conhecer as variações e praticar até jogar de memória.')),
    groups.map((g) => h('section', { class: 'opgroup' }, h('h2', {}, g.title), h('div', { class: 'openings reps' }, items.filter((o) => o.group === g.id).map(card)))));
  return { el, title: 'Aberturas' };
}

async function variationsPage(id) {
  const o = await api.get('/api/openings/' + id);
  const rows = o.variations.map((v, i) => {
    const [label, tone] = status(o.rep, v.path);
    const moves = v.path.split(' ').map((san, k) => (k % 2 === 0 ? k / 2 + 1 + '. ' : '') + san).join(' ');
    return h('li', { class: 'varrow' }, miniBoard(v.fen, 112, o.side === 'black'),
      h('div', {}, h('b', {}, v.name), h('span', { class: 'chip ' + tone }, label), h('p', { class: 'faint' }, moves),
        h('div', { class: 'tools' }, h('a', { class: 'btn', href: `#/aprender/aberturas/${id}/praticar/${i}` }, 'Estudar'),
          h('a', { class: 'btn primary', href: `#/aprender/aberturas/${id}/praticar/${i}/memoria` }, 'Jogar de memória'))));
  });
  const el = h('section', { class: 'learn variations' },
    h('header', { class: 'learnhead' }, h('a', { class: 'crumb', href: '#/aprender/aberturas' }, 'Aberturas'), h('h1', {}, o.name),
      h('p', { class: 'read' }, 'Uma variação fica dominada quando você a joga de memória duas vezes seguidas sem errar.')),
    openingTabs(id, 'variacoes'), h('ol', { class: 'varlist' }, rows));
  return { el, title: o.name };
}

/** Only the moves of one written line, so the trainer follows that variation. */
const prune = (node, sans, i = 0) => (i >= sans.length ? node : { ...node, kids: [prune(node.kids.find((k) => k.san === sans[i]), sans, i + 1)] });

async function practise(id, n, how) {
  const o = await api.get('/api/openings/' + id);
  return trainer(o, o.variations[n] || null, how === 'memoria' ? 'drill' : 'learn');
}

/** `opening`: from the catalog. `only`: one of its variations, or null for all of them. */
async function trainer(opening, only, startMode) {
  const rep = await api.get('/api/repertoire/' + opening.rep);
  if (only) rep.tree = prune(rep.tree, only.path.split(' '));
  const mySide = rep.side === 'white' ? 'w' : 'b';
  const root = rep.tree;
  const board = new Board(h('div'), { coords: true, interactive: false, flipped: rep.side === 'black' });
  let mode = startMode, trail = [], node = root, busy = false, fails = 0, mistakes = 0, token = 0;

  const title = h('div', { class: 'big' }, opening.name);
  const statusLine = h('div', { class: 'statusline' }, h('span', { class: 'sq' }), title,
    h('span', { class: 'chip cobalt', style: { marginLeft: 'auto' } }, `${SIDE[rep.side]}, ${rep.eco}`));
  const feedback = h('div', { class: 'feedback', role: 'status' });
  const guide = h('div', { class: 'rep-guide' });
  const choices = h('div', { class: 'rep-choices' });
  const list = h('div', { class: 'moveline' });
  const progress = h('p', { class: 'faint rep-count' });
  const backBtn = h('button', { class: 'btn', type: 'button' }, 'Voltar um lance');
  const hintBtn = h('button', { class: 'btn', type: 'button' }, 'Dica');
  const restartBtn = h('button', { class: 'btn', type: 'button' }, 'Recomeçar');
  const nextBtn = h('button', { class: 'btn primary', type: 'button' }, 'Próxima linha');
  nextBtn.hidden = true;

  const say = (kind, strong, span) => {
    feedback.className = 'feedback ' + kind; feedback.textContent = '';
    if (strong) append(feedback, [h('strong', {}, strong), span ? h('span', {}, span) : null]);
  };
  const mine = (n) => turnOf(n) === mySide;
  const path = () => trail.map((k) => k.san).join(' ');
  const rankName = (k) => rep.ranks[Math.min(k.rank, rep.ranks.length - 1)];

  function drawList() {
    list.textContent = '';
    trail.forEach((k, n) => list.append(h('span', { class: 'mv' + (k.mine ? ' mine' : '') }, (n % 2 === 0 ? Math.floor(n / 2) + 1 + '. ' : '') + k.san)));
  }
  function drawProgress() {
    const lines = leaves(root);
    const total = lines.length, got = lines.filter((p) => (store.of(rep.id)[p] || 0) >= MASTERED).length;
    progress.textContent = `${got} de ${plural(total, 'variação dominada', 'variações dominadas')}${mode === 'drill' ? '. Acerte sem erro duas vezes seguidas para dominar.' : ''}`;
  }

  // lines under `n` that are not learned yet (the drill leans on these)
  const pending = (n, p) => (n.kids.length ? n.kids.reduce((s, k) => s + pending(k, p ? p + ' ' + k.san : k.san), 0) : (store.of(rep.id)[p] || 0) < MASTERED ? 1 : 0);
  function pickReply(n) {
    const base = path();
    const open = n.kids.filter((k) => pending(k, base ? base + ' ' + k.san : k.san));
    const pool = open.length ? open : n.kids;
    const weights = pool.map((k) => 3 - Math.min(k.rank, 2));
    let r = Math.random() * weights.reduce((a, b) => a + b, 0);
    return pool.find((_, i) => (r -= weights[i]) < 0) || pool[0];
  }

  function show(k, animate = true) {
    board.setPosition(k.fen, { animate, moves: animate ? [uci(k.uci)] : [] });
    board.setLastMove(...uci(k.uci));
  }

  async function play(k, animate = true) {
    trail.push(k); node = k;
    show(k, animate);
    drawList();
  }

  async function step() {
    const mineTok = token;
    board.setArrows([]); board.setMarks({});
    choices.textContent = ''; guide.textContent = '';
    if (!node.kids.length) return finish();
    if (mine(node)) {
      busy = false;
      board.setInteractive(true, mySide);
      backBtn.disabled = !trail.length;
      if (mode === 'learn') {
        const book = node.kids;
        board.setArrows(book.map((k, i) => ({ from: uci(k.uci)[0], to: uci(k.uci)[1], color: i === 0 ? 'green' : 'gold' })));
        say('info', book.length > 1 ? 'Jogue um destes lances.' : 'Jogue o lance indicado.', 'A seta mostra o lance do livro.');
        append(guide, book.map((k) => h('p', { class: 'read' }, h('strong', {}, k.san + ': '), k.note || 'Lance do livro nesta posição.')));
      } else {
        say('info', 'Sua vez.', fails ? 'Tente outro lance.' : 'Jogue o lance do livro.');
      }
      return;
    }
    board.setInteractive(false);
    backBtn.disabled = !trail.length;
    if (mode === 'drill' || node.kids.length === 1) {
      busy = true;
      await wait(mode === 'drill' ? 550 : 650);
      if (mineTok !== token) return;
      const k = mode === 'drill' ? pickReply(node) : node.kids[0];
      await play(k);
      say('info', `O adversário jogou ${k.san}.`, mode === 'learn' ? (k.note || '') : '');
      return step();
    }
    // study mode, several common replies: you decide which one to follow
    busy = false;
    say('info', 'O adversário pode jogar:', 'Escolha uma resposta para ver o melhor lance contra ela.');
    append(choices, node.kids.map((k) => {
      const b = h('button', { class: 'rep-choice', type: 'button' }, h('b', {}, k.san), h('span', { class: 'chip ' + (k.rank === 0 ? 'cobalt' : '') }, rankName(k)),
        h('small', {}, k.note || ''));
      b.addEventListener('click', async () => { if (busy) return; busy = true; await play(k); say('info', `O adversário jogou ${k.san}.`, k.note || ''); step(); });
      return b;
    }));
  }

  function finish() {
    board.setInteractive(false);
    const p = path();
    if (mode === 'drill') {
      store.record(rep.id, p, mistakes === 0);
      drawProgress();
      const n = store.of(rep.id)[p];
      say('good', mistakes === 0 ? (n >= MASTERED ? 'Linha dominada.' : 'Linha sem erros.') : `Linha completa, com ${plural(mistakes, 'erro', 'erros')}.`,
        mistakes === 0 ? (n >= MASTERED ? 'Você jogou de memória duas vezes seguidas.' : 'Mais uma vez sem errar e ela conta como aprendida.') : 'Ela volta mais vezes no treino.');
      nextBtn.hidden = false; nextBtn.focus();
    } else {
      say('good', 'Fim desta linha.', 'Volte um lance e escolha outra resposta do adversário, ou passe para o treino.');
    }
  }

  async function onMove({ from, to, uci: u }) {
    if (busy || !mine(node)) return false;
    const hit = node.kids.find((k) => k.uci === u);
    if (!hit) {
      fails++; mistakes++;
      board.setMarks({ [to]: 'bad' }); setTimeout(() => board.setMarks({}), 700);
      const book = node.kids.map((k) => k.san).join(' ou ');
      if (mode === 'learn') say('bad', 'Não é o lance do livro.', `Jogue ${book}.`);
      else if (fails >= 2) {
        board.setArrows(node.kids.map((k) => ({ from: uci(k.uci)[0], to: uci(k.uci)[1], color: 'green' })));
        say('bad', 'Fora do livro.', `O lance é ${book}.${node.kids[0].note ? ' ' + node.kids[0].note : ''}`);
      } else say('bad', 'Fora do livro.', 'Tente outro lance.');
      return false;
    }
    busy = true; fails = 0;
    board.setInteractive(false);
    board.setArrows([]);
    await play(hit, false);
    board.showBadge(to, 'best');
    say('good', 'No livro.', hit.note || '');
    guide.textContent = '';
    await wait(700);
    step();
    return true;
  }

  function reset() {
    token++; busy = false; fails = 0; mistakes = 0;
    trail = []; node = root; nextBtn.hidden = true;
    board.clearBadge?.();
    board.setPosition(root.fen, { animate: false }); board.setLastMove(null);
    drawList(); drawProgress();
    hintBtn.hidden = mode !== 'drill';
    say('', '');
    step();
  }

  async function back() {
    if (!trail.length) return;
    token++; busy = false; mistakes = mode === 'drill' ? mistakes : 0;
    do {
      trail.pop();
      node = trail.length ? trail[trail.length - 1] : root;
    } while (trail.length && !mine(node) && node.kids.length === 1);
    nextBtn.hidden = true;
    board.setPosition(node.fen, { animate: false });
    node === root ? board.setLastMove(null) : board.setLastMove(...uci(node.uci));
    drawList(); say('', '');
    step();
  }

  const modeSeg = segmented({ label: 'Modo', value: mode, onChange: (v) => { mode = v; modeSeg.set(v); reset(); },
    options: [{ value: 'learn', label: 'Estudar' }, { value: 'drill', label: 'De memória' }] });
  board.opts.onMove = onMove;
  backBtn.addEventListener('click', back);
  restartBtn.addEventListener('click', () => reset());
  nextBtn.addEventListener('click', () => reset());
  hintBtn.addEventListener('click', () => {
    if (!mine(node) || busy) return;
    mistakes++;
    const k = node.kids[0];
    board.setMarks({ [uci(k.uci)[0]]: 'hint' });
    say('info', 'Mexa a peça marcada.');
  });

  const el = h('section', { class: 'split' }, h('div', {}, statusLine, h('div', { class: 'stage noeval' }, board.host)),
    h('div', { class: 'sheet' },
      h('section', {}, h('a', { class: 'crumb', href: '#/aprender/aberturas' }, 'Aberturas'), h('h3', {}, opening.name), openingTabs(opening.id, 'praticar'),
        h('p', { class: 'read' }, only ? `Variação: ${only.name}.` : 'Todas as variações: você escolhe as respostas do adversário.')),
      h('section', {}, h('div', { style: { marginBottom: '10px' } }, modeSeg), progress, feedback, guide, choices, list,
        h('div', { class: 'tools' }, backBtn, hintBtn, restartBtn, nextBtn))));
  reset();
  return { el, title: opening.name, destroy() { token++; board.destroy(); } };
}
