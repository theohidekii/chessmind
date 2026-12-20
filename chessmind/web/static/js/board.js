// The board component: an SVG board with glazed tiles, animated pieces, drag and click moves,
// arrows and square marks. It has no chess rules: legal moves come from the server.
import { pieceSprite } from './pieces.js';
import { api } from './api.js';
import { BADGES } from './format.js';

const NS = 'http://www.w3.org/2000/svg';
const FILES = 'abcdefgh';

export function ensureSprite() {
  if (document.getElementById('piece-sprite')) return;
  const holder = document.createElement('div');
  holder.id = 'piece-sprite';
  holder.innerHTML = pieceSprite();
  document.body.prepend(holder);
}

function el(tag, attrs = {}, parent) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}

export function parseFen(fen) {
  const [placement, turn = 'w'] = fen.split(' ');
  const map = {};
  placement.split('/').forEach((row, i) => {
    let f = 0;
    for (const ch of row) {
      if (/\d/.test(ch)) f += +ch;
      else {
        const color = ch === ch.toUpperCase() ? 'w' : 'b';
        map[FILES[f] + (8 - i)] = color + ch.toLowerCase();
        f++;
      }
    }
  });
  return { map, turn };
}

export function squareName(file, rank) { return FILES[file] + (rank + 1); }
const fileOf = (sq) => FILES.indexOf(sq[0]);
const rankOf = (sq) => +sq[1] - 1;

export class Board {
  constructor(host, opts = {}) {
    ensureSprite();
    this.host = host;
    this.opts = { flipped: false, interactive: false, coords: true, side: 'both', onMove: null, ...opts };
    this.fen = null;
    this.turn = 'w';
    this.pieces = [];          // {el, sq, pc}
    this.marks = new Map();    // key -> element
    this.sel = null;
    this.legal = null;
    this.legalFen = null;
    this.busy = false;
    this.drag = null;
    this._build();
  }

  // ---------- construction ----------
  _build() {
    this.host.classList.add('board');
    this.host.classList.toggle('interactive', this.opts.interactive);
    this.host.textContent = '';
    const svg = el('svg', { viewBox: '0 0 800 800', role: 'img', 'aria-label': 'Tabuleiro de xadrez' }, this.host);
    this.svg = svg;
    const defs = el('defs', {}, svg);
    const gloss = el('linearGradient', { id: 'gloss', x1: 0, y1: 0, x2: 1, y2: 1 }, defs);
    el('stop', { offset: '0', 'stop-color': '#fff', 'stop-opacity': '.26' }, gloss);
    el('stop', { offset: '.45', 'stop-color': '#fff', 'stop-opacity': '.03' }, gloss);
    el('stop', { offset: '1', 'stop-color': '#0b1633', 'stop-opacity': '.12' }, gloss);
    const tile = el('pattern', { id: 'tile', width: 100, height: 100, patternUnits: 'userSpaceOnUse' }, defs);
    el('rect', { width: 100, height: 100, fill: 'url(#gloss)' }, tile);
    el('rect', { x: .75, y: .75, width: 98.5, height: 98.5, fill: 'none', stroke: '#0b1633', 'stroke-opacity': '.22', 'stroke-width': 1.5 }, tile);
    const glow = el('radialGradient', { id: 'checkGlow' }, defs);
    el('stop', { offset: '0', 'stop-color': '#e0452e', 'stop-opacity': '.95' }, glow);
    el('stop', { offset: '.7', 'stop-color': '#e0452e', 'stop-opacity': '.35' }, glow);
    el('stop', { offset: '1', 'stop-color': '#e0452e', 'stop-opacity': '0' }, glow);
    // quatrefoil motif for the dark tiles (azulejo)
    const motif = el('g', { id: 'motif' }, defs);
    for (const a of [0, 90, 180, 270]) {
      el('ellipse', { cx: 50, cy: 31, rx: 8, ry: 13, fill: '#fff', 'fill-opacity': '.10', transform: `rotate(${a} 50 50)` }, motif);
    }
    el('circle', { cx: 50, cy: 50, r: 4.5, fill: '#fff', 'fill-opacity': '.14' }, motif);

    this.gSquares = el('g', {}, svg);
    this.gMarks = el('g', {}, svg);
    this.gTile = el('rect', { width: 800, height: 800, fill: 'url(#tile)', 'pointer-events': 'none' }, svg);
    this.gCoords = el('g', {}, svg);
    this.gLegal = el('g', { 'pointer-events': 'none' }, svg);
    this.gPieces = el('g', {}, svg);
    this.gArrows = el('g', { 'pointer-events': 'none' }, svg);
    this.gBadge = el('g', { 'pointer-events': 'none' }, svg);
    this._drawSquares();
    this._introDone = true;
    if (this.opts.interactive) this._bindInput();
  }

  _xy(sq) {
    const f = fileOf(sq), r = rankOf(sq);
    return [(this.opts.flipped ? 7 - f : f) * 100, (this.opts.flipped ? r : 7 - r) * 100];
  }

  _drawSquares() {
    this.gSquares.textContent = '';
    this.gCoords.textContent = '';
    for (let f = 0; f < 8; f++) {
      for (let r = 0; r < 8; r++) {
        const sq = squareName(f, r);
        const [x, y] = this._xy(sq);
        const dark = (f + r) % 2 === 0;
        const rect = el('rect', { x, y, width: 100, height: 100, class: dark ? 'sq-d' : 'sq-l', 'data-sq': sq }, this.gSquares);
        const motifUse = dark ? el('use', { href: '#motif', x, y }, this.gSquares) : null;
        if (this.opts.intro && !this._introDone) {       // one orchestrated moment: tiles glaze in diagonally
          const delay = (f + (7 - r)) * 36;
          for (const n of [rect, motifUse]) if (n) n.style.animation = `tileIn .6s ${delay}ms var(--ease) both`;
        }
      }
    }
    if (!this.opts.coords) return;
    for (let i = 0; i < 8; i++) {
      const f = this.opts.flipped ? 7 - i : i;
      const r = this.opts.flipped ? i : 7 - i;
      const bottomSq = squareName(f, this.opts.flipped ? 7 : 0);
      const leftSq = squareName(this.opts.flipped ? 7 : 0, r);
      const bd = ((f + (this.opts.flipped ? 7 : 0)) % 2) === 0;
      const ld = (((this.opts.flipped ? 7 : 0) + r) % 2) === 0;
      const t1 = el('text', { x: i * 100 + 88, y: 792, 'text-anchor': 'end', class: 'coord ' + (bd ? 'on-d' : 'on-l') }, this.gCoords);
      t1.textContent = FILES[f];
      const t2 = el('text', { x: 8, y: i * 100 + 20, class: 'coord ' + (ld ? 'on-d' : 'on-l') }, this.gCoords);
      t2.textContent = r + 1;
      void bottomSq; void leftSq;
    }
  }

  // ---------- public API ----------
  setFlipped(flipped) {
    if (this.opts.flipped === flipped) return;
    this.opts.flipped = flipped;
    this._drawSquares();
    for (const p of this.pieces) this._place(p.el, p.sq);
    this._redrawMarks();
    this._redrawArrows();
  }

  setInteractive(on, side) {
    this.opts.interactive = on;
    if (side) this.opts.side = side;
    this.host.classList.toggle('interactive', on);
    if (on && !this._bound) this._bindInput();
    this._refreshMine();
  }

  setPosition(fen, { animate = true, moves = [] } = {}) {
    this.clearBadge();
    const { map, turn } = parseFen(fen);
    this.fen = fen;
    this.turn = turn;
    this.legal = null;
    this.sel = null;
    this._clearLegalDots();
    const want = { ...map };
    const loose = [];
    for (const p of this.pieces) {
      if (want[p.sq] === p.pc) { delete want[p.sq]; p.keep = true; } else { p.keep = false; loose.push(p); }
    }
    const remaining = Object.entries(want);
    // explicit hints first (the move that was just played)
    for (const [from, to] of moves) {
      const p = loose.find((q) => q.sq === from && !q.keep);
      const idx = remaining.findIndex(([sq]) => sq === to);
      if (p && idx >= 0 && remaining[idx][1][0] === p.pc[0]) {
        const pc = remaining[idx][1];
        if (pc === p.pc || pc[1] !== p.pc[1]) { // same piece, or a promotion
          this._retarget(p, to, pc, animate);
          remaining.splice(idx, 1);
        }
      }
    }
    for (const p of loose) {
      if (p.keep) continue;
      let best = -1, bd = 1e9;
      remaining.forEach(([sq, pc], i) => {
        if (pc !== p.pc) return;
        const d = Math.hypot(fileOf(sq) - fileOf(p.sq), rankOf(sq) - rankOf(p.sq));
        if (d < bd) { bd = d; best = i; }
      });
      if (best >= 0) {
        this._retarget(p, remaining[best][0], p.pc, animate);
        remaining.splice(best, 1);
      }
    }
    for (const p of this.pieces.filter((q) => !q.keep)) this._remove(p, animate);
    this.pieces = this.pieces.filter((q) => q.keep);
    for (const [sq, pc] of remaining) this._add(sq, pc, animate);
    this._refreshMine();
  }

  setLastMove(from, to) {
    this._setMarks('last', from ? [[from, 'mk-last'], [to, 'mk-last']] : []);
  }

  setCheck(sq) {
    this._setMarks('check', sq ? [[sq, 'mk-check']] : []);
  }

  /** marks: {e4: 'good' | 'bad' | 'hint'} */
  setMarks(marks) {
    this._setMarks('extra', Object.entries(marks || {}).map(([sq, kind]) => [sq, 'mk-' + kind]));
  }

  setArrows(arrows) {
    this.arrows = arrows || [];
    this._redrawArrows();
  }

  lock(on) { this.busy = on; }

  /** The grade mark (brilliant, blunder...) on the corner of the square the piece landed on. */
  showBadge(sq, label, { celebrate = false } = {}) {
    this.clearBadge();
    const info = BADGES[label];
    if (!info || !sq) return;
    const [x, y] = this._xy(sq);
    const cx = x + 82, cy = y + 18;
    const g = el('g', { class: 'badge', transform: `translate(${cx} ${cy})` }, this.gBadge);
    const pop = el('g', { class: 'badge-pop' }, g);
    if (info.big) {
      for (let i = 0; i < 10; i++) {
        const a = (i / 10) * Math.PI * 2;
        el('line', { x1: Math.cos(a) * 30, y1: Math.sin(a) * 30, x2: Math.cos(a) * 46, y2: Math.sin(a) * 46, class: 'burst', style: `stroke:${info.color}; animation-delay:${0.22 + i * 0.015}s` }, g);
      }
      el('circle', { r: 26, class: 'badge-ring', style: `stroke:${info.color}` }, g);
    }
    el('circle', { r: 25, fill: info.color, stroke: '#fff', 'stroke-width': 4 }, pop);
    const t = el('text', { y: 10, 'text-anchor': 'middle', class: 'badge-glyph' }, pop);
    t.textContent = info.glyph;
    if (celebrate && info.big) this._callout(label, info);
  }

  /** Checkmate: the losing king topples with a red pulse, the winner's pieces hop in a wave, a callout names it. */
  checkmate(winner) {
    const loser = winner === 'w' ? 'b' : 'w';
    const king = this.pieces.find((p) => p.pc === loser + 'k');
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    this._callout('mate', { color: '#b8892b', say: 'Xeque-mate!' });
    if (!king || calm) return;
    const [x, y] = this._xy(king.sq);
    const ring = el('circle', { cx: x + 50, cy: y + 50, r: 46, class: 'mate-ring' }, this.gBadge);
    ring.animate([{ opacity: .9, transform: 'scale(.4)' }, { opacity: 0, transform: 'scale(3)' }],
      { duration: 1100, iterations: 2, easing: 'ease-out' });
    king.el.parentNode.append(king.el);
    this._toppled = king.el;
    const at = (el, dx, dy, extra = '') => `translate(${el._at[0] + dx}px, ${el._at[1] + dy}px) ${extra}`;
    const k = king.el;
    k.animate([{ transform: at(k, 0, 0) }, { transform: at(k, 0, -6, 'rotate(-12deg)'), offset: .2 },
      { transform: at(k, 0, -6, 'rotate(-12deg)'), offset: .35 }, { transform: at(k, 14, 22, 'rotate(84deg)') }],
      { duration: 900, delay: 250, easing: 'cubic-bezier(.5,0,.9,.6)', fill: 'forwards' });
    this.pieces.filter((p) => p.pc[0] === winner).forEach((p, i) => p.el.animate(
      [{ transform: at(p.el, 0, 0) }, { transform: at(p.el, 0, -14, 'scale(1.08)') }, { transform: at(p.el, 0, 0) }],
      { duration: 520, delay: 700 + i * 70, easing: 'ease-in-out' }));
  }

  clearBadge() {
    this._toppled?.getAnimations().forEach((a) => a.cancel());
    this._toppled = null;
    this.gBadge.textContent = '';
    this.host.querySelector('.callout')?.remove();
  }

  _callout(label, info) {
    this.host.querySelector('.callout')?.remove();
    const c = document.createElement('div');
    c.className = 'callout';
    c.style.setProperty('--c', info.color);
    c.textContent = info.say;
    this.host.append(c);
    setTimeout(() => c.remove(), 2200);
    if (label === 'blunder' || label === 'mistake') {
      this.host.classList.remove('shake');
      void this.host.offsetWidth;
      this.host.classList.add('shake');
      setTimeout(() => this.host.classList.remove('shake'), 500);
    }
  }

  destroy() {
    window.removeEventListener('pointermove', this._onMove);
    window.removeEventListener('pointerup', this._onUp);
    this.host.textContent = '';
  }

  // ---------- pieces ----------
  _place(node, sq) {
    const [x, y] = this._xy(sq);
    node._at = [x, y];
    node.style.transform = `translate(${x}px, ${y}px)`;
  }

  /** Glides a piece from one point to another: the time grows with the distance, the piece lifts a little
   *  and is drawn above the others, so it never slides underneath a neighbour. */
  _glide(node, from, to) {
    const dist = Math.hypot(to[0] - from[0], to[1] - from[1]) / 100;
    if (!dist || !node.animate || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    node.parentNode?.appendChild(node);
    node.style.transition = 'none';
    const at = (p, k) => `translate(${p[0]}px, ${p[1]}px) scale(${k})`;
    const mid = [(from[0] + to[0]) / 2, (from[1] + to[1]) / 2];
    const a = node.animate([{ transform: at(from, 1) }, { transform: at(mid, 1.12), offset: 0.5 }, { transform: at(to, 1) }],
      { duration: Math.min(560, 200 + dist * 60), easing: 'cubic-bezier(.32,.72,.24,1)' });
    a.onfinish = a.oncancel = () => { node.style.transition = ''; };
  }

  _add(sq, pc, animate) {
    const g = el('g', { class: 'pc' + (animate ? ' new' : ''), 'data-sq': sq }, this.gPieces);
    el('use', { href: '#' + pc, width: 100, height: 100 }, g);
    g.dataset.pc = pc;
    this._place(g, sq);
    if (animate) requestAnimationFrame(() => requestAnimationFrame(() => g.classList.remove('new')));
    this.pieces.push({ el: g, sq, pc });
  }

  _retarget(p, sq, pc, animate) {
    if (pc !== p.pc) {                         // promotion: swap the drawing
      p.pc = pc;
      p.el.firstChild.setAttribute('href', '#' + pc);
      p.el.dataset.pc = pc;
    }
    const from = p.el._at;
    p.sq = sq;
    p.el.dataset.sq = sq;
    p.keep = true;
    if (!animate) p.el.style.transition = 'none';
    this._place(p.el, sq);
    if (!animate) requestAnimationFrame(() => (p.el.style.transition = ''));
    else if (from) this._glide(p.el, from, p.el._at);
  }

  _remove(p, animate) {
    if (!animate) { p.el.remove(); return; }
    p.el.classList.add('gone');
    setTimeout(() => p.el.remove(), 220);
  }

  _refreshMine() {
    for (const p of this.pieces) {
      const mine = this.opts.interactive && (this.opts.side === 'both' ? p.pc[0] === this.turn : p.pc[0] === this.opts.side && p.pc[0] === this.turn);
      p.el.classList.toggle('mine', !!mine);
    }
  }

  // ---------- marks and arrows ----------
  _setMarks(key, entries) {
    for (const [k, node] of [...this.marks]) if (k.startsWith(key + ':')) { node.remove(); this.marks.delete(k); }
    this._markData = this._markData || {};
    this._markData[key] = entries;
    entries.forEach(([sq, cls], i) => this._drawMark(key + ':' + i, sq, cls));
  }

  _drawMark(id, sq, cls) {
    const [x, y] = this._xy(sq);
    const node = cls === 'mk-check'
      ? el('circle', { cx: x + 50, cy: y + 50, r: 54, class: cls }, this.gMarks)
      : el('rect', { x, y, width: 100, height: 100, class: cls }, this.gMarks);
    this.marks.set(id, node);
  }

  _redrawMarks() {
    for (const node of this.marks.values()) node.remove();
    this.marks.clear();
    for (const [key, entries] of Object.entries(this._markData || {})) {
      entries.forEach(([sq, cls], i) => this._drawMark(key + ':' + i, sq, cls));
    }
  }

  _redrawArrows() {
    this.gArrows.textContent = '';
    (this.arrows || []).forEach((a, i) => {
      const [x1, y1] = this._xy(a.from).map((v) => v + 50);
      const [x2, y2] = this._xy(a.to).map((v) => v + 50);
      const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1;
      const ux = dx / len, uy = dy / len;
      const w = a.width || 15, head = 44;
      const g = el('g', { class: 'arrow-g' }, this.gArrows);
      g.style.animationDelay = `${i * 60}ms`;
      el('line', { x1: x1 + ux * 14, y1: y1 + uy * 14, x2: x2 - ux * head * .8, y2: y2 - uy * head * .8,
        'stroke-width': w, class: 'arrow ' + (a.color || 'gold') }, g);
      const bx = x2 - ux * head, by = y2 - uy * head, px = -uy * head * .55, py = ux * head * .55;
      el('polygon', { points: `${x2 - ux * 4},${y2 - uy * 4} ${bx + px},${by + py} ${bx - px},${by - py}`,
        class: 'arrow-head ' + (a.color || 'gold') }, g);
    });
  }

  // ---------- legal move dots ----------
  _clearLegalDots() {
    this.gLegal.textContent = '';
    this._setMarks('sel', []);
  }

  async _loadLegal() {
    if (this.legal && this.legalFen === this.fen) return this.legal;
    const fen = this.fen;
    const data = await api.legal(fen);
    if (fen === this.fen) { this.legal = data; this.legalFen = fen; }
    return data;
  }

  async _select(sq) {
    this._clearLegalDots();
    this.sel = sq;
    const data = await this._loadLegal();
    if (this.sel !== sq) return;
    this._setMarks('sel', [[sq, 'mk-sel']]);
    const occupied = new Set(this.pieces.map((p) => p.sq));
    for (const to of data.moves[sq] || []) {
      const [x, y] = this._xy(to);
      if (occupied.has(to)) el('circle', { cx: x + 50, cy: y + 50, r: 44, class: 'ring-legal' }, this.gLegal);
      else el('circle', { cx: x + 50, cy: y + 50, r: 15, class: 'dot-legal' }, this.gLegal);
    }
  }

  // ---------- input ----------
  _squareAt(ev) {
    const r = this.svg.getBoundingClientRect();
    const x = ((ev.clientX - r.left) / r.width) * 8, y = ((ev.clientY - r.top) / r.height) * 8;
    if (x < 0 || y < 0 || x >= 8 || y >= 8) return null;
    const f = Math.floor(x), rr = Math.floor(y);
    return squareName(this.opts.flipped ? 7 - f : f, this.opts.flipped ? rr : 7 - rr);
  }

  _bindInput() {
    this._bound = true;
    this._onMove = (ev) => this._dragMove(ev);
    this._onUp = (ev) => this._dragEnd(ev);
    this.svg.addEventListener('pointerdown', (ev) => this._down(ev));
    window.addEventListener('pointermove', this._onMove);
    window.addEventListener('pointerup', this._onUp);
  }

  _canMove(piece) {
    if (!piece || this.busy || !this.opts.interactive) return false;
    if (piece.pc[0] !== this.turn) return false;
    return this.opts.side === 'both' || this.opts.side === piece.pc[0];
  }

  async _down(ev) {
    if (ev.button !== 0 || !this.fen) return;
    const sq = this._squareAt(ev);
    if (!sq) return;
    const piece = this.pieces.find((p) => p.sq === sq);
    if (this.sel && this.sel !== sq && !(piece && this._canMove(piece))) {
      const from = this.sel;
      const data = await this._loadLegal();
      if ((data.moves[from] || []).includes(sq)) return this._try(from, sq);
      this._clearLegalDots();
      this.sel = null;
      return;
    }
    if (!this._canMove(piece)) return;
    // the drag state is set BEFORE any await: a quick click's pointerup can arrive while the legal moves load,
    // and a late-set drag would be picked up by the next click and play the same move twice
    this.drag = { piece, startX: ev.clientX, startY: ev.clientY, moved: false, sq };
    piece.el.classList.add('dragging');
    this.svg.setPointerCapture?.(ev.pointerId);
    if (this.sel === sq) { this._clearLegalDots(); this.sel = null; }
    else await this._select(sq);
  }

  _dragMove(ev) {
    const d = this.drag;
    if (!d) return;
    if (!d.moved && Math.hypot(ev.clientX - d.startX, ev.clientY - d.startY) > 5) d.moved = true;
    if (!d.moved) return;
    const r = this.svg.getBoundingClientRect();
    const x = ((ev.clientX - r.left) / r.width) * 800 - 50, y = ((ev.clientY - r.top) / r.height) * 800 - 50;
    d.piece.el.style.transform = `translate(${x}px, ${y}px) scale(1.08)`;
  }

  async _dragEnd(ev) {
    const d = this.drag;
    if (!d) return;
    this.drag = null;
    d.piece.el.classList.remove('dragging');
    if (!d.moved) { this._place(d.piece.el, d.piece.sq); return; }
    const to = this._squareAt(ev);
    const data = await this._loadLegal();
    if (to && to !== d.sq && (data.moves[d.sq] || []).includes(to)) {
      this._place(d.piece.el, to);
      return this._try(d.sq, to, true);
    }
    this._place(d.piece.el, d.piece.sq);          // snap back
  }

  async _try(from, to, alreadyShown = false) {
    const data = await this._loadLegal();
    let promotion = null;
    if (data.promotions.includes(from + to)) {
      promotion = await this._askPromotion(to);
      if (!promotion) { this.setPosition(this.fen, { animate: false }); return; }
    }
    this._clearLegalDots();
    this.sel = null;
    if (!alreadyShown) {
      const p = this.pieces.find((q) => q.sq === from);
      if (p) this._place(p.el, to);
    }
    let ok = false;
    if (this.opts.onMove) {
      this.busy = true;
      try { ok = await this.opts.onMove({ from, to, promotion, uci: from + to + (promotion || '') }); }
      finally { this.busy = false; }
    }
    if (ok === false) {                                                  // rejected: put the piece back
      for (const p of this.pieces) this._place(p.el, p.sq);            // the optimistic move only moved the element
      this.setPosition(this.fen, { animate: true });
    }
  }

  _askPromotion(to) {
    return new Promise((resolve) => {
      const color = this.turn;
      const [x, y] = this._xy(to);
      const box = document.createElement('div');
      box.className = 'promo';
      const w = this.svg.getBoundingClientRect().width;
      box.style.width = (w / 8) * 4 + 16 + 'px';
      box.style.left = Math.max(0, Math.min(w - ((w / 8) * 4 + 16), (x / 800) * w - (w / 8) * 1.5)) + 'px';
      box.style.top = Math.max(0, Math.min(w - (w / 8) - 16, (y / 800) * w)) + 'px';
      for (const t of ['q', 'r', 'b', 'n']) {
        const b = document.createElement('button');
        b.type = 'button';
        b.setAttribute('aria-label', { q: 'Dama', r: 'Torre', b: 'Bispo', n: 'Cavalo' }[t]);
        b.innerHTML = `<svg viewBox="0 0 100 100"><use href="#${color}${t}" width="100" height="100"/></svg>`;
        b.addEventListener('click', () => { box.remove(); resolve(t); });
        box.appendChild(b);
      }
      const cancel = (ev) => { if (!box.contains(ev.target)) { box.remove(); document.removeEventListener('pointerdown', cancel, true); resolve(null); } };
      setTimeout(() => document.addEventListener('pointerdown', cancel, true), 0);
      this.host.appendChild(box);
      box.querySelector('button').focus();
    });
  }
}

/** A small read-only board in a fixed pixel size (cards and covers). */
export function miniBoard(fen, size, flip = false) {
  const host = document.createElement('div');
  host.className = 'mini';
  host.style.setProperty('--mini', size + 'px');
  const b = new Board(host, { coords: false, interactive: false, flipped: flip });
  b.setPosition(fen, { animate: false });
  host.board = b;
  return host;
}
