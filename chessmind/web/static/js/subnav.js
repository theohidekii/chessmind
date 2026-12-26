// The second level of navigation: the tabs inside a section (Jogar, Aprender, one opening).
import { h } from './dom.js';

export const subnav = (label, items, active) => h('nav', { class: 'subnav', 'aria-label': label },
  items.map(([id, text, href]) => h('a', { href, 'aria-current': id === active ? 'page' : null }, text)));

/** A page inside a section: the section's tabs above it. */
export const inHub = (bar, page) => ({ el: h('div', { class: 'hub' }, bar, page.el), title: page.title, destroy: () => page.destroy?.() });

export const openingTabs = (id, active) => subnav('Abertura', [
  ['entender', 'Entender', `#/aprender/aberturas/${id}`],
  ['variacoes', 'Variações', `#/aprender/aberturas/${id}/variacoes`],
  ['praticar', 'Praticar', `#/aprender/aberturas/${id}/praticar`]], active);
