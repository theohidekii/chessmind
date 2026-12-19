// Ajustes: installation, learned strength, data, AI key status, safety notes, quit.
import { h, append, toggle } from '../dom.js';
import { api } from '../api.js';
import { store } from '../store.js';
import { confirmDialog, guard, toast } from '../ui.js';

const SIZE = { stockfish: '~80 MB', eco: '~395 KB', syzygy: '~4,4 MB' };

export async function render() {
  const [checks, ai, strength] = await Promise.all([api.get('/api/setup/checks'), api.get('/api/ai'), api.get('/api/strength')]);
  const settings = store.state?.settings || {};

  // ---------- installation ----------
  const rows = h('div', { class: 'checks' });
  const bars = new Map();
  function drawChecks(data) {
    rows.textContent = '';
    bars.clear();
    for (const c of data.checks) {
      const bar = h('progress', { max: 1, value: 0, hidden: true });
      const msg = h('small', { class: 'faint' });
      bars.set(c.fix, { bar, msg });
      const btn = c.fix && !c.ok ? h('button', { class: 'btn small', type: 'button', disabled: data.busy },
        `Baixar${SIZE[c.fix] ? ' (' + SIZE[c.fix] + ')' : ''}`) : null;
      btn?.addEventListener('click', async () => {
        const go = await confirmDialog({ title: 'Baixar ' + c.label + '?', warn: false, confirm: 'Baixar',
          body: `O arquivo vem do site oficial do projeto e fica na pasta engine/ do ChessMind. Tamanho aproximado: ${SIZE[c.fix] || 'pequeno'}.` });
        if (go) guard(() => api.post('/api/setup/install', { fix: c.fix }));
      });
      rows.append(h('div', { class: 'check' }, h('span', { class: 'chip ' + (c.ok ? 'mata' : c.required ? 'urucum' : 'gold') }, c.ok ? 'Pronto' : c.required ? 'Falta' : 'Opcional'),
        h('div', {}, h('b', {}, c.label), h('small', { class: 'faint' }, c.detail), msg, bar), btn));
    }
  }
  drawChecks(checks);
  const onSetup = async (e) => {
    const d = e.detail, b = bars.get(d.fix);
    if (d.done) { drawChecks(await api.get('/api/setup/checks')); return; }
    if (!b) return;
    b.msg.textContent = d.msg || '';
    b.bar.hidden = d.frac == null;
    if (d.frac != null) b.bar.value = d.frac;
  };
  window.addEventListener('cm-setup', onSetup);

  // ---------- strength ----------
  const strengthBox = h('div');
  function drawStrength(levels) {
    strengthBox.textContent = '';
    if (!levels.length) { strengthBox.append(h('p', { class: 'faint' }, 'Ainda não há níveis aprendidos. A força adaptativa começa a registrar na primeira partida contra um bot.')); return; }
    strengthBox.append(h('table', { class: 'tbl' }, h('thead', {}, h('tr', {}, ['Adversário', 'Força atual', 'Partidas', 'V-E-D'].map((t) => h('th', {}, t)))),
      h('tbody', {}, levels.map((l) => h('tr', {}, h('td', {}, l.name), h('td', {}, String(l.elo)), h('td', {}, String(l.games)), h('td', {}, `${l.wins}-${l.draws}-${l.losses}`))))));
    const reset = h('button', { class: 'btn small', type: 'button', style: { marginTop: '12px' } }, 'Zerar níveis aprendidos');
    reset.addEventListener('click', async () => {
      if (!(await confirmDialog({ title: 'Zerar a força aprendida?', body: 'O coach volta a começar abaixo do máximo contra cada adversário.', confirm: 'Zerar' }))) return;
      await guard(() => api.post('/api/strength/reset'));
      drawStrength([]);
      toast('ok', 'Níveis zerados.');
    });
    strengthBox.append(reset);
  }
  drawStrength(strength.levels);

  // ---------- switches ----------
  const set = (k) => (v) => guard(() => api.post('/api/settings', { [k]: v }));
  const folder = (which) => () => guard(() => api.post('/api/folder', { which }));
  const quit = async () => {
    if (!(await confirmDialog({ title: 'Encerrar o ChessMind?', body: 'O coach para e esta janela fecha.', confirm: 'Encerrar', stop: true }))) return;
    await api.post('/api/quit').catch(() => {});
    document.body.textContent = 'ChessMind encerrado. Você já pode fechar esta janela.';
  };

  const section = (title, ...kids) => h('section', { class: 'setsec' }, h('h2', {}, title), ...kids);
  const el = h('div', { class: 'learn settings' },
    h('header', { class: 'learnhead' }, h('h1', {}, 'Ajustes')),
    section('Instalação', h('p', { class: 'read' }, 'O que o ChessMind precisa para funcionar. O Stockfish é obrigatório; os demais melhoram a análise.'), rows),
    section('Força adaptativa', h('p', { class: 'read' }, 'Contra cada bot, o coach começa abaixo do máximo e só sobe depois de perder. Estes são os níveis aprendidos.'), strengthBox),
    section('Livros e dados',
      toggle({ label: 'Usar livro de aberturas', hint: 'Joga as primeiras jogadas de um livro, sem gastar tempo calculando.', checked: settings.book, onChange: set('book') }),
      toggle({ label: 'Coletar imagens do tabuleiro', hint: 'Guarda casas rotuladas em dataset/ para um reconhecedor de peças futuro. Fica só neste computador.', checked: settings.collect, onChange: set('collect') })),
    section('Explicação com IA',
      h('p', { class: 'read' }, ai.available ? 'Pronta. O botão Explicar usa a chave da variável de ambiente ANTHROPIC_API_KEY, que nunca é salva em arquivo.'
        : 'Indisponível: ' + (ai.reason || 'defina a variável de ambiente ANTHROPIC_API_KEY e reinicie o ChessMind.'))),
    section('Pastas', h('div', { class: 'tools', style: { marginTop: 0 } },
      h('button', { class: 'btn', type: 'button', on: { click: folder('games') } }, 'Abrir partidas salvas'),
      h('button', { class: 'btn', type: 'button', on: { click: folder('logs') } }, 'Abrir registros'))),
    section('Uso responsável',
      h('p', { class: 'read' }, 'Use o ChessMind contra bots do computador e para análise. Usar um motor em partidas contra pessoas viola as regras de jogo limpo do chess.com e do Lichess e pode banir a conta.'),
      h('p', { class: 'read' }, 'O piloto automático só age em páginas de partida contra bot do chess.com. Mesmo assim, os termos de uso do site proíbem automação: o risco é seu.')),
    section('Encerrar', h('button', { class: 'btn stop', type: 'button', on: { click: quit } }, 'Encerrar o ChessMind')));
  return { el, title: 'Ajustes', destroy() { window.removeEventListener('cm-setup', onSetup); } };
}
