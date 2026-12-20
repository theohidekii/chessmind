// Jogar: the live coach. The board mirrors the game in the coach's Chrome.
import { h, append, toggle, segmented } from '../dom.js';
import { api } from '../api.js';
import { Board } from '../board.js';
import { store } from '../store.js';
import { evalBar } from '../evalbar.js';
import { parseEval, shortLabel, GRADES } from '../format.js';
import { confirmDialog, infoDialog, toast, guard } from '../ui.js';

const ARROW_COLORS = ['gold', 'blue', 'ink'];

export function render() {
  const board = new Board(h('div'), { coords: true, intro: !sessionStorage.getItem('cm-intro') });
  sessionStorage.setItem('cm-intro', '1');
  const bar = evalBar();
  const statusBig = h('span', { class: 'big' }, 'Parado');
  const statusSub = h('span', { class: 'sub' });
  const statusLine = h('div', { class: 'statusline' }, h('span', { class: 'sq' }), statusBig, statusSub);

  const moves = h('ol', { class: 'moves', 'aria-label': 'Melhores lances' });
  const line = h('p', { class: 'lineread' });
  const grade = h('div', { class: 'grade' });
  const startBtn = h('button', { class: 'btn primary big block', type: 'button' }, 'Iniciar coach');
  const explainBtn = h('button', { class: 'btn small', type: 'button' }, 'Explicar o 1º lance');

  const chromeStep = h('li', {}, h('span', { class: 'n' }, '1'),
    h('div', {}, 'Chrome do coach', h('small', {}, 'Abre uma janela separada do seu Chrome de sempre.')),
    h('button', { class: 'btn small', type: 'button', on: { click: () => guard(() => api.post('/api/chrome/open')) } }, 'Abrir Chrome'));
  const calBtn = h('button', { class: 'btn small', type: 'button', on: { click: () => guard(() => api.post('/api/calibrate')) } }, 'Calibrar');
  const calSmall = h('small', {}, 'Com a partida na posição inicial.');
  const calStep = h('li', {}, h('span', { class: 'n' }, '2'), h('div', {}, 'Calibração', calSmall), calBtn);

  const logBox = h('div', { class: 'logbox' });
  const optHost = h('div', { class: 'optgrid' });
  let optsBuilt = false;
  const pending = {};

  startBtn.addEventListener('click', () => guard(async () => {
    const s = store.state;
    await api.post(s.running ? '/api/stop' : '/api/start');
  }));
  explainBtn.addEventListener('click', () => guard(async () => {
    const s = store.state;
    if (!s.sugg.length) return;
    explainBtn.disabled = true;
    try {
      const r = await api.post('/api/explain', { fen: s.fen, best_san: s.sugg[0].san, line: s.line, eval: s.sugg[0].ev });
      infoDialog({ title: `Por que ${s.sugg[0].san}?`, body: h('p', { class: 'read' }, r.text) });
    } catch (e) {
      infoDialog({ title: 'Explicação indisponível', body: h('p', { class: 'read' }, e.message) });
    } finally { explainBtn.disabled = false; }
  }));

  function set(key, value) { return guard(() => api.post('/api/settings', { [key]: value })); }

  function buildOptions(s) {
    optsBuilt = true;
    const st = s.settings;
    const t = (key, label, hint, extra = {}) => toggle({
      label, hint, checked: st[key], onChange: (v) => set(key, v), ...extra,
    });
    const presetSeg = segmented({
      label: 'Força do motor', value: st.preset,
      options: s.presets.map((p) => ({ value: p, label: p.split(' ')[0] })), onChange: (v) => set('preset', v),
    });
    const linesSeg = segmented({
      label: 'Jogadas sugeridas', value: st.lines, options: [1, 2, 3].map((n) => ({ value: n, label: String(n) })),
      onChange: (v) => set('lines', v),
    });
    const auto = toggle({
      label: 'Jogar sozinho', hint: 'Só contra os bots do chess.com.', checked: st.autoplay, warn: true,
      onChange: async (v, input) => {
        if (v && !(await confirmDialog({
          title: 'Jogar sozinho?',
          body: h('div', { class: 'read' }, h('p', {}, 'O ChessMind vai clicar no tabuleiro do Chrome do coach e jogar por você.'),
            h('p', {}, 'Use somente em partidas contra bots. Contra pessoas isso viola as regras do site e pode banir a conta.')),
          confirm: 'Ativar',
        }))) { input.checked = false; return; }
        set('autoplay', v);
      },
    });
    const next = toggle({
      label: 'Começar a próxima partida sozinho', hint: 'Até 10 partidas seguidas.', checked: st.next_game, warn: true,
      onChange: async (v, input) => {
        if (v && !(await confirmDialog({
          title: 'Próxima partida sozinho?',
          body: h('p', { class: 'read' }, 'Ao fim de cada partida contra bot, o ChessMind clica em Nova partida ou Revanche e continua (no máximo 10 seguidas). Só age com “Jogar sozinho” ligado.'),
          confirm: 'Ativar',
        }))) { input.checked = false; return; }
        set('next_game', v);
      },
    });
    const adaptive = t('adaptive', 'Força adaptativa', 'Começa abaixo do máximo e só sobe se você perder.');
    pending.adaptiveHint = adaptive.querySelector('.hint');
    const delay = h('input', { type: 'range', min: '0.3', max: '4', step: '0.1', value: st.delay, 'aria-label': 'Atraso base' });
    const delayVal = h('span', { class: 'faint' }, st.delay.toFixed(1) + ' s');
    delay.addEventListener('input', () => { delayVal.textContent = (+delay.value).toFixed(1) + ' s'; });
    delay.addEventListener('change', () => set('delay', +delay.value));
    const plies = segmented({
      label: 'Lances na previsão', value: st.plies, options: [4, 6, 8, 12].map((n) => ({ value: n, label: String(n) })),
      onChange: (v) => set('plies', v),
    });
    pending.refs = { presetSeg, linesSeg, auto, next, plies, delay, delayVal, arrows: null };
    const row = (label, ctl) => h('div', { class: 'optrow' }, h('span', {}, label), ctl);
    const keep = (key, node) => { pending[key] = node; return node; };
    optHost.append(
      h('h4', {}, 'Motor'),
      row('Força', presetSeg), row('Jogadas sugeridas', linesSeg), row('Lances na previsão', plies),
      keep('arrows', t('show_arrows', 'Setas no tabuleiro do Chrome')),
      keep('ponder', t('ponder', 'Pensar na vez do adversário', 'Analisa as respostas mais prováveis dele.')),
      keep('book', t('book', 'Livro de aberturas e tablebases')),
      h('div', { style: { height: '14px' } }),
      h('h4', {}, 'Jogar sozinho'),
      auto, keep('humanize', t('humanize', 'Ritmo humano', 'Atraso conforme a posição e o relógio.')), adaptive,
      h('div', { class: 'optrow' }, h('span', {}, 'Atraso base'), h('span', { style: { display: 'flex', gap: '10px', alignItems: 'center', width: '55%' } }, delay, delayVal)),
      next,
    );
    pending.toggles = { show_arrows: pending.arrows, ponder: pending.ponder, book: pending.book, humanize: pending.humanize, adaptive };
  }

  let lastFen = null, badgeKey;
  function update(s) {
    statusLine.dataset.kind = s.status.kind;
    statusBig.textContent = s.running ? s.status.text.replace(/\.$/, '') : 'Coach parado';
    statusSub.textContent = s.running && s.last_move ? '' : '';
    startBtn.textContent = s.running ? 'Parar' : 'Iniciar coach';
    startBtn.classList.toggle('stop', s.running);
    startBtn.classList.toggle('primary', !s.running);
    startBtn.disabled = s.status.text === 'Parando...';

    const flipped = !s.white_bottom;
    board.setFlipped(flipped);
    if (s.fen !== lastFen) {
      board.setPosition(s.fen, { animate: lastFen !== null });
      lastFen = s.fen;
      board.setCheck(null);
    }
    const lm = s.last_move, key = lm ? lm.number + lm.san : null;
    if (badgeKey === undefined) badgeKey = key;                      // a grade already there when the page opened is not news
    else if (key && key !== badgeKey && lm.uci) { badgeKey = key; board.showBadge(lm.uci.slice(2, 4), lm.label, { celebrate: true }); }
    board.setArrows(s.sugg.slice(0, 3).map((m, i) => ({ from: m.uci.slice(0, 2), to: m.uci.slice(2, 4), color: ARROW_COLORS[i], width: i ? 11 : 15 })));

    // evaluation: the engine scores from the side to move; the bar shows White's point of view
    if (s.sugg.length) {
      const e = parseEval(s.sugg[0].ev);
      const whiteToMove = s.fen.split(' ')[1] === 'w';
      bar.set(whiteToMove ? e.pawns : -e.pawns, flipped, shortLabel(whiteToMove ? e : { ...e, pawns: -e.pawns }));
    } else bar.set(null, flipped, '');

    moves.textContent = '';
    if (!s.sugg.length) {
      moves.append(h('li', {}, h('span', { class: 'empty' },
        s.running ? 'Aguardando a sua vez.' : 'Inicie o coach para ver os melhores lances.')));
    }
    s.sugg.forEach((m, i) => {
      const e = parseEval(m.ev);
      moves.append(h('li', {}, h('span', { class: 'rank' }, String(i + 1)), h('span', { class: 'san notation' }, m.san),
        h('span', { class: 'ev ' + (e.kind === 'pos' ? 'pos' : e.kind === 'neg' ? 'neg' : '') }, e.label)));
    });
    line.textContent = s.line || '';
    if (s.line && s.line_tag) line.append(h('span', { class: 'tag chip gold' }, s.line_tag));
    explainBtn.hidden = !s.sugg.length;

    grade.textContent = '';
    if (s.last_move) {
      const g = GRADES[s.last_move.label];
      append(grade, [h('span', { class: 'muted' }, `Seu lance ${s.last_move.number} ${s.last_move.san}`),
        h('span', { class: 'chip ' + g.tone }, g.label),
        ['best', 'excellent'].includes(s.last_move.label) ? null : h('span', { class: 'muted' }, 'melhor era ' + s.last_move.best)]);
    }

    calStep.classList.toggle('done', !!s.calibration);
    calSmall.textContent = s.calibration ? `Pronta. Você joga de ${s.calibration.white_bottom ? 'brancas' : 'pretas'}.` : 'Com a partida na posição inicial.';
    calBtn.disabled = s.running || s.busy.calibrating;
    calBtn.textContent = s.busy.calibrating ? 'Calibrando…' : s.calibration ? 'Calibrar de novo' : 'Calibrar';

    if (!optsBuilt) buildOptions(s);
    const st = s.settings;
    for (const [k, node] of Object.entries(pending.toggles)) node.input.checked = !!st[k];
    pending.refs.auto.input.checked = !!st.autoplay;
    pending.refs.next.input.checked = !!st.next_game;
    pending.refs.presetSeg.set(st.preset);
    pending.refs.linesSeg.set(st.lines);
    pending.refs.plies.set(st.plies);
    if (s.strength) pending.adaptiveHint.textContent = `Agora: ${s.strength.elo ? 'Elo ' + s.strength.elo : 'força máxima'}${s.strength.name ? ' contra ' + s.strength.name : ''}.`;
    logBox.textContent = s.log.join('\n') || 'Sem mensagens ainda.';
    logBox.scrollTop = logBox.scrollHeight;
  }

  const stage = h('div', { class: 'stage' }, h('div', { class: 'evalhost' }, bar), board.host);
  const panel = h('div', { class: 'sheet' },
    h('section', {}, h('h3', {}, 'Melhores lances'), moves, line, grade,
      h('div', { class: 'tools' }, explainBtn)),
    h('section', {}, startBtn),
    h('section', {}, h('h4', {}, 'Conexão'), h('ol', { class: 'steps' }, chromeStep, calStep)),
    h('section', {}, optHost),
    h('section', {}, h('details', {}, h('summary', {}, 'Registro do coach'), logBox)),
  );
  const el = h('section', { class: 'split' }, h('div', {}, statusLine, stage), panel);

  const unsub = store.subscribe(update);
  return { el, title: 'Jogar', destroy() { unsub(); board.destroy(); } };
}
