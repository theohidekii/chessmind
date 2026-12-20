// App entry: hash router, live state connection, top bar status.
import { ensureSprite } from './board.js';
import { connectEvents } from './api.js';
import { store } from './store.js';
import { toast } from './ui.js';

const PAGES = {
  jogar: () => import('./pages/play.js'),
  puzzles: () => import('./pages/puzzles.js'),
  praticar: () => import('./pages/practice.js'),
  aprender: () => import('./pages/learn.js'),
  aberturas: () => import('./pages/aberturas.js'),
  partidas: () => import('./pages/games.js'),
  perfil: () => import('./pages/profile.js'),
  ajustes: () => import('./pages/settings.js'),
};
const view = document.getElementById('view');
let current = null;
let token = 0;

function parseHash() {
  const parts = location.hash.replace(/^#\/?/, '').split('/').filter(Boolean).map(decodeURIComponent);
  return { name: PAGES[parts[0]] ? parts[0] : 'jogar', params: parts.slice(1) };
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
