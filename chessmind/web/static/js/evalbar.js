import { h } from './dom.js';
import { frac } from './format.js';

/** Vertical evaluation bar. `set(whitePawns, flipped, label)`; white is at the bottom unless the board is flipped. */
export function evalBar() {
  const white = h('div', { class: 'white-side', style: { height: '50%' } });
  const num = h('span', { class: 'num bottom' }, '');
  const node = h('div', { class: 'evalbar', role: 'img', 'aria-label': 'Avaliação da posição' }, white,
    h('div', { class: 'mid' }), num);
  node.set = (whitePawns, flipped, label) => {
    const f = whitePawns === null ? 0.5 : frac(whitePawns);
    white.style.height = f * 100 + '%';
    white.style.bottom = flipped ? 'auto' : '0';
    white.style.top = flipped ? '0' : 'auto';
    const whiteAhead = whitePawns !== null && whitePawns >= 0;
    // the number sits on the side that is ahead
    const atBottom = flipped ? !whiteAhead : whiteAhead;
    num.className = 'num ' + (atBottom ? 'bottom' : 'top');
    num.style.color = whiteAhead ? 'var(--ink)' : 'var(--porcelain)';
    num.textContent = whitePawns === null ? '' : label;
    node.setAttribute('aria-label', 'Avaliação da posição: ' + (label || 'igual'));
  };
  return node;
}
