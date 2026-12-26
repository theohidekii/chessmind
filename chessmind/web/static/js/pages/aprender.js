// Aprender: lessons, openings and the glossary, in one section.
import { subnav, inHub } from '../subnav.js';
import * as learn from './learn.js';

const bar = (active) => subnav('Aprender', [['aulas', 'Aulas', '#/aprender'], ['aberturas', 'Aberturas', '#/aprender/aberturas'],
  ['glossario', 'Glossário', '#/aprender/glossario']], active);

export async function render(params = []) {
  const [first, ...rest] = params;
  if (first === 'licao' && rest[0]) return learn.lessonPage(rest[0]);
  if (first === 'aberturas') {
    const openings = await import('./aberturas.js');
    return rest.length ? openings.render(rest) : inHub(bar('aberturas'), await openings.render([]));
  }
  if (first === 'glossario') return inHub(bar('glossario'), await learn.glossaryPage());
  return inHub(bar('aulas'), await learn.render());
}
