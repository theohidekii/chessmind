// Partidas > chess.com: fetch your latest games, import them with an engine analysis, list daily games in progress.
import { h, append } from '../dom.js';
import { api } from '../api.js';
import { store } from '../store.js';
import { guard } from '../ui.js';
import { OUTCOMES, plural } from '../format.js';

const when = (end) => new Date(end * 1000).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
const CLASSES = { bullet: 'Bullet', blitz: 'Blitz', rapid: 'Rápida', daily: 'Diária' };

export function chesscomPanel(onImported) {
  const body = h('div', { class: 'cc-body' });
  const el = h('section', { class: 'chesscom' }, h('h2', {}, 'Chess.com'), body);
  let user = store.state?.settings?.chesscom_user || '';
  let data = null;

  const importing = () => store.state?.busy?.importing;

  function login() {
    const input = h('input', { type: 'text', class: 'field', placeholder: 'seu usuário no chess.com', value: user, 'aria-label': 'Usuário no chess.com', maxlength: 25, autocomplete: 'off', spellcheck: 'false' });
    const go = h('button', { class: 'btn primary', type: 'submit' }, 'Buscar minhas partidas');
    const form = h('form', { class: 'ccform' }, input, go);
    form.addEventListener('submit', (e) => { e.preventDefault(); user = input.value.trim(); if (user) sync(); });
    body.textContent = '';
    append(body, [h('p', { class: 'read' }, 'Digite seu usuário para trazer as últimas partidas. Só o nome de usuário é enviado, e só para o chess.com; nenhuma senha é necessária.'), form]);
    input.focus();
  }

  async function sync() {
    body.textContent = '';
    body.append(h('p', { class: 'faint' }, 'Buscando no chess.com…'));
    const r = await guard(() => api.post('/api/chesscom/sync', { user }));
    if (!r) { login(); return; }
    data = r; user = r.user;
    paint();
  }

  async function analyse(ids) {
    await guard(() => api.post('/api/chesscom/import', { ids }));
    paint();
  }

  function paint() {
    if (!data) return;
    const busy = importing();
    const fresh = data.games.filter((g) => !g.saved);
    const head = h('div', { class: 'cchead' }, h('b', {}, user),
      h('button', { class: 'btn', type: 'button', onclick: sync }, 'Atualizar'),
      h('button', { class: 'btn quiet', type: 'button', onclick: () => { data = null; login(); } }, 'Trocar usuário'),
      fresh.length ? h('button', { class: 'btn primary', type: 'button', disabled: !!busy, onclick: () => analyse(fresh.map((g) => g.id)) }, `Analisar as ${fresh.length} novas`) : null);
    const prog = busy ? h('div', { class: 'ccprog', role: 'status' }, h('span', {}, `Analisando a partida ${busy.game} de ${busy.of}…`), h('progress', { max: 1, value: busy.frac })) : null;
    const rows = data.games.map((g) => {
      const o = OUTCOMES[g.outcome];
      const act = g.saved ? h('a', { class: 'btn', href: '#/partidas/' + g.saved }, 'Abrir análise')
        : h('button', { class: 'btn', type: 'button', disabled: !!busy, onclick: () => analyse([g.id]) }, 'Analisar');
      return h('div', { class: 'ccrow' },
        h('span', { class: 'when' }, when(g.end)),
        h('span', { class: 'who' }, g.opponent.name, g.opponent.rating ? h('span', { class: 'faint' }, ' ' + g.opponent.rating) : null),
        h('span', { class: 'opn' }, [CLASSES[g.time_class] || g.time_class, g.color === 'white' ? 'brancas' : 'pretas', g.opening].filter(Boolean).join(' · ')),
        o ? h('span', { class: 'chip ' + o.tone, title: g.how || '' }, o.label) : h('span', { class: 'chip' }, '—'), act);
    });
    const daily = data.daily.length ? h('div', { class: 'ccdaily' }, h('h4', {}, 'Em andamento (por correspondência)'),
      data.daily.map((d) => h('div', { class: 'ccrow' }, h('span', { class: 'who' }, d.opponent),
        h('span', { class: 'chip ' + (d.my_turn ? 'good' : '') }, d.my_turn ? 'Sua vez' : 'Vez do adversário'),
        h('a', { class: 'btn', href: d.url, target: '_blank', rel: 'noopener noreferrer' }, 'Abrir no chess.com')))) : null;
    body.textContent = '';
    append(body, [head, prog, data.games.length ? h('div', { class: 'cclist' }, rows) : h('p', { class: 'faint' }, 'Nenhuma partida encontrada nos últimos meses.'), daily,
      h('p', { class: 'faint ccnote' }, 'Partidas ao vivo (bullet, blitz e rápidas) só aparecem aqui depois de terminar: o chess.com não publica as que estão em andamento. Para acompanhar uma ao vivo, abra o chess.com no Chrome e use Jogar; ao final ela é salva e analisada sozinha.')]);
  }

  const unsub = store.subscribe(() => { if (data) paint(); }, { immediate: false });
  const done = () => onImported?.();
  window.addEventListener('cm-imported', done);
  if (user) sync(); else login();
  el.destroy = () => { unsub(); window.removeEventListener('cm-imported', done); };
  return el;
}
