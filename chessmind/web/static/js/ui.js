import { h } from './dom.js';

export function toast(kind, text) {
  const node = h('div', { class: 'toast ' + kind, role: 'status' }, text);
  document.getElementById('toasts').append(node);
  setTimeout(() => node.remove(), kind === 'error' ? 8000 : 4500);
}

const modal = () => document.getElementById('modal');

/** Opens the shared dialog; resolves with the pressed action's value. */
export function dialog({ title, body, actions, warn = false }) {
  return new Promise((resolve) => {
    const m = modal();
    const buttons = actions.map((a) => h('button', {
      type: 'button', class: 'btn ' + (a.primary ? 'primary' : '') + (a.stop ? ' stop' : ''),
      on: { click: () => { m.close(); resolve(a.value); } },
    }, a.label));
    m.textContent = '';
    m.append(h('div', { class: 'dlg' + (warn ? ' warn' : '') }, h('h3', {}, title),
      body instanceof Node ? body : h('div', { class: 'read' }, body), h('div', { class: 'actions' }, buttons)));
    m.onclose = () => resolve(null);
    m.showModal();
    m.querySelector('.btn.primary, .btn')?.focus();
  });
}

export const confirmDialog = ({ title, body, confirm = 'Confirmar', cancel = 'Cancelar', warn = true, stop = false }) =>
  dialog({ title, body, warn, actions: [{ label: cancel, value: false }, { label: confirm, value: true, primary: !stop, stop }] })
    .then((v) => v === true);

export const infoDialog = ({ title, body }) =>
  dialog({ title, body, actions: [{ label: 'Fechar', value: true, primary: true }] });

export async function guard(fn, fallback) {
  try { return await fn(); } catch (e) { toast('error', e.message || fallback || 'Algo deu errado.'); return undefined; }
}
