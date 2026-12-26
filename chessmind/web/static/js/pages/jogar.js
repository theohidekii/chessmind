// Jogar: the live coach and the practice table, in one section.
import { subnav, inHub } from '../subnav.js';

export async function render(params = []) {
  const table = params[0] === 'mesa';
  const mod = await (table ? import('./practice.js') : import('./play.js'));
  const page = await mod.render();
  return inHub(subnav('Jogar', [['coach', 'Coach ao vivo', '#/jogar'], ['mesa', 'Contra o bot ou sozinho', '#/jogar/mesa']], table ? 'mesa' : 'coach'), page);
}
