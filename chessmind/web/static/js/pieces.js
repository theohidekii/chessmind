// Hand-drawn piece set. Each piece is a list of closed shapes; the outline comes from painting every
// shape's stroke first and every fill on top, so overlapping shapes read as one silhouette.
// White pieces: porcelain with an ink outline. Black pieces: ink with a pale rim (readable on cobalt).

const BASE = '<rect x="23" y="80" width="54" height="10" rx="4"/>';

const SHAPES = {
  p: [
    '<circle cx="50" cy="30" r="11.5"/>',
    '<rect x="37" y="40" width="26" height="8" rx="4"/>',
    '<path d="M42 47h16c1 9 6 15 12 23 2 3 3 6 3 11H27c0-5 1-8 3-11 6-8 11-14 12-23z"/>',
    BASE,
  ],
  r: [
    '<path d="M27 40V21h11v7h8v-7h8v7h8v-7h11v19z"/>',
    '<path d="M31 40h38l-3 28H34z"/>',
    '<path d="M28 68h44l3 13H25z"/>',
    BASE,
  ],
  n: [
    '<path d="M29 81c0-13 4-23 13-31-7 1-13-3-16-9-1-3 0-6 3-9l7-8 1-12 8 8c4-2 8-2 12-1 14 6 21 22 19 62z"/>',
    BASE,
  ],
  b: [
    '<path d="M50 14c12 8 19 19 15 31-2 5-5 8-4 11H39c1-3-2-6-4-11-4-12 3-23 15-31z"/>',
    '<circle cx="50" cy="12" r="5"/>',
    '<rect x="35" y="55" width="30" height="8" rx="4"/>',
    '<path d="M40 62h20l6 19H34z"/>',
    BASE,
  ],
  q: [
    '<path d="M23 26l8 30h38l8-30-14 14-7-24-7 24-7-24-7 24z"/>',
    '<circle cx="23" cy="24" r="4.5"/><circle cx="37" cy="14" r="4.5"/><circle cx="50" cy="11" r="4.5"/>' +
      '<circle cx="63" cy="14" r="4.5"/><circle cx="77" cy="24" r="4.5"/>',
    '<rect x="29" y="55" width="42" height="9" rx="4"/>',
    '<path d="M33 63h34l6 18H27z"/>',
    BASE,
  ],
  k: [
    '<path d="M46 6h8v7h7v8h-7v6h-8v-6h-7v-8h7z"/>',
    '<path d="M28 56c-3-18 7-29 22-29s25 11 22 29z"/>',
    '<rect x="26" y="55" width="48" height="9" rx="4"/>',
    '<path d="M33 63h34l6 18H27z"/>',
    BASE,
  ],
};

// thin interior lines (drawn last, in the "detail" colour)
const DETAILS = {
  p: '',
  r: '<path d="M33 40h34M31 68h38" />',
  n: '<circle cx="42" cy="29" r="2.6" class="dot"/><circle cx="25" cy="41" r="1.8" class="dot"/>' +
     '<path d="M58 20c10 8 13 24 11 44" />',
  b: '<path d="M47 27l9 11" /><path d="M38 62h24" />',
  q: '<path d="M35 63h30" />',
  k: '<path d="M50 14v10M45 19h10" /><path d="M35 63h30" />',
};

export function pieceSprite() {
  const defs = [];
  for (const type of Object.keys(SHAPES)) {
    for (const color of ['w', 'b']) {
      const shapes = SHAPES[type].join('');
      defs.push(
        `<symbol id="${color}${type}" viewBox="0 0 100 100" class="pc-${color}">` +
          `<g class="outline">${shapes}</g><g class="fill">${shapes}</g>` +
          `<g class="detail">${DETAILS[type]}</g></symbol>`
      );
    }
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" style="position:absolute" aria-hidden="true"><defs>${defs.join('')}</defs></svg>`;
}

export const PIECE_NAMES = { p: 'peão', n: 'cavalo', b: 'bispo', r: 'torre', q: 'dama', k: 'rei' };
