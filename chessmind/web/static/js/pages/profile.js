// Início: what to do today, and who you are as a player. Results, accuracy, puzzles, lessons and the weak spots to work on next.
import { h } from '../dom.js';
import { api } from '../api.js';
import { store } from '../store.js';
import { plural } from '../format.js';
import { trendChart, table, pct } from '../charts.js';
import { weaknessPanel } from './weakness.js';

const cell = (n, label) => h('div', {}, h('b', {}, String(n)), h('span', {}, label));

const saved = (key) => { try { return JSON.parse(localStorage.getItem(key)) || {}; } catch { return {}; } };
const doneLessons = () => saved('cm-learn').lessons || {};

/** The first variation not yet mastered, preferring an opening you already started. */
function nextVariation(openings) {
  const rep = saved('cm-rep');
  const started = openings.filter((o) => rep[o.rep]);
  for (const opening of [...started, ...openings]) {
    const index = opening.variations.findIndex((v) => (rep[opening.rep]?.[v.path] || 0) < 2);
    if (index >= 0) return { opening, index, variation: opening.variations[index] };
  }
  return null;
}

export async function render() {
  const weak = api.get('/api/weakness');
  const [{ stats }, cat, idx, book] = await Promise.all([api.get('/api/games'), api.get('/api/puzzles/catalogue'), api.get('/api/learn/index'), api.get('/api/openings')]);
  const w = await weak.catch(() => null);
  const t = stats.total, ps = cat.stats;
  const user = store.state?.settings?.chesscom_user;
  const lessons = idx.tracks.flatMap((x) => x.lessons).length;
  const top = w?.weaknesses?.[0];
  const gems = w ? w.brilliant + w.great : 0;

  const task = (title, text, href) => h('li', {}, h('a', { href }, h('b', {}, title), h('span', {}, text)));
  const pending = nextVariation(book.items);
  const lesson = top ? top.lessons[0] : idx.tracks.flatMap((x) => x.lessons).find((l) => !doneLessons()[l.id]);
  const plan = h('section', { class: 'nextstep' }, h('h2', {}, 'Plano de hoje'), h('ol', {},
    task('Puzzles', ps.today ? `${plural(ps.today, 'resolvido', 'resolvidos')} hoje. Continue.` : 'Resolva alguns para aquecer.', '#/puzzles'),
    pending ? task('Abertura', `${pending.opening.name}: ${pending.variation.name}.`, `#/aprender/aberturas/${pending.opening.id}/praticar/${pending.index}`) : null,
    lesson ? task(top ? 'Sua fraqueza' : 'Aula', top ? `${top.title}: “${lesson.title}”.` : lesson.title, '#/aprender/licao/' + lesson.id) : null));

  const el = h('div', { class: 'learn profile' },
    h('header', { class: 'learnhead' }, h('h1', {}, user ? `Olá, ${user}` : 'Início'),
      h('p', { class: 'read' }, t.games ? `${plural(t.games, 'partida analisada', 'partidas analisadas')}. ` + (user ? '' : 'Conecte seu usuário do chess.com em Partidas para importar as últimas.') : 'Ainda não há partidas analisadas.')),
    plan,
    h('section', { class: 'gsum' },
      h('div', { class: 'statrow wide' }, cell(t.win, 'vitórias'), cell(t.draw, 'empates'), cell(t.loss, 'derrotas'), cell(t.accuracy == null ? '—' : t.accuracy + '%', 'precisão média')),
      h('div', { class: 'statrow wide' }, cell(ps.solved, 'puzzles resolvidos'), cell(`${ps.streak} (${ps.best_streak})`, 'sequência (melhor)'),
        cell(`${Object.keys(doneLessons()).length}/${lessons}`, 'lições concluídas'), cell(gems, 'lances brilhantes e ótimos'))),
    weaknessPanel(Promise.resolve(w)),
    t.games && stats.trend.length > 1 ? h('section', {}, h('h3', {}, 'Precisão por partida'), trendChart(stats.trend),
      h('p', { class: 'read' }, `Nos seus lances: ${plural(stats.errors.inaccuracy, 'imprecisão', 'imprecisões')}, ${plural(stats.errors.mistake, 'erro', 'erros')} e ${plural(stats.errors.blunder, 'gafe', 'gafes')}.`)) : null,
    t.games ? h('section', { class: 'gtables' },
      h('div', {}, h('h4', {}, 'Por adversário'), table(stats.opponents.slice(0, 8).map((r) => [r.name + (r.rating ? ' (' + r.rating + ')' : ''), `${r.win}-${r.draw}-${r.loss}`, r.accuracy == null ? '—' : r.accuracy + '%']), ['Adversário', 'V-E-D', 'Precisão'])),
      h('div', {}, h('h4', {}, 'Por abertura'), table(stats.openings.slice(0, 8).map((r) => [r.name, pct(r.win, r.games), r.accuracy == null ? '—' : r.accuracy + '%']), ['Abertura', 'Vitórias', 'Precisão']))) : null);
  return { el, title: 'Início' };
}
