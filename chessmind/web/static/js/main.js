// App entry: hash router, live state connection, top bar status.
import { ensureSprite } from './board.js';
import { connectEvents } from './api.js';
import { store } from './store.js';
import { toast } from './ui.js';

const PAGES = {
  inicio: () => import('./pages/profile.js'),
  jogar: () => import('./pages/jogar.js'),
  aprender: () => import('./pages/aprender.js'),
  puzzles: () => import('./pages/puzzles.js'),
  partidas: () => import('./pages/games.js'),
  ajustes: () => import('./pages/settings.js'),
};
// addresses from before the sections were merged
const MOVED = [[/^praticar/, 'jogar/mesa'], [/^perfil/, 'inicio'], [/^aberturas/, 'aprender/aberturas'], [/^aprender\/abertura\//, 'aprender/aberturas/']];
const view = document.getElementById('view');
let current = null;
let token = 0;

function parseHash() {
  let path = location.hash.replace(/^#\/?/, '');
  const moved = MOVED.find(([re]) => re.test(path));
  if (moved) { path = path.replace(...moved); history.replaceState(null, '', '#/' + path); }
  const parts = path.split('/').filter(Boolean).map(decodeURIComponent);
  return { name: PAGES[parts[0]] ? parts[0] : 'inicio', params: parts.slice(1) };
}

async function navigate() {
  const { name, params } = parseHash();
  const mine = ++token;
  document.querySelectorAll('[data-route]').forEach((a) => {
    if (a.dataset.route === name) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  });
  try {
    const mod = await PAGES[name]();
    if (mine !== token) return;
    current?.destroy?.();
    view.textContent = '';
    current = await mod.render(params);
    if (mine !== token) { current?.destroy?.(); return; }
    view.append(current.el);
    window.scrollTo(0, 0);
    document.title = (current.title ? current.title + ' · ' : '') + 'ChessMind';
  } catch (e) {
    console.error(e);
    view.textContent = '';
    view.append(Object.assign(document.createElement('p'), { textContent: 'Não foi possível abrir esta tela: ' + e.message }));
  }
}

function paintPill(state) {
  const pill = document.getElementById('enginepill');
  pill.dataset.kind = state.status.kind;
  pill.querySelector('.txt').textContent = state.running ? state.status.text : 'Coach parado';
}

ensureSprite();
store.subscribe(paintPill, { immediate: false });
connectEvents({
  state: (s) => store.update(s),
  toast: (t) => toast(t.kind, t.text),
  imported: (d) => window.dispatchEvent(new CustomEvent('cm-imported', { detail: d })),
  setup: (d) => window.dispatchEvent(new CustomEvent('cm-setup', { detail: d })),
  offline: () => { document.body.dataset.offline = '1'; },
  online: () => { delete document.body.dataset.offline; },
});
window.addEventListener('hashchange', navigate);
navigate();
