// Perfil: who you are as a player. Results, accuracy, puzzles, lessons and the weak spots to work on next.
import { h } from '../dom.js';
import { api } from '../api.js';
import { store } from '../store.js';
import { plural } from '../format.js';
import { trendChart, table, pct } from '../charts.js';
import { weaknessPanel } from './weakness.js';

const cell = (n, label) => h('div', {}, h('b', {}, String(n)), h('span', {}, label));

function lessonsDone() {
  try { return Object.keys(JSON.parse(localStorage.getItem('cm-learn'))?.lessons || {}).length; } catch { return 0; }
}

export async function render() {
  const weak = api.get('/api/weakness');
  const [{ stats }, cat, idx] = await Promise.all([api.get('/api/games'), api.get('/api/puzzles/catalogue'), api.get('/api/learn/index')]);
  const w = await weak.catch(() => null);
  const t = stats.total, ps = cat.stats;
  const user = store.state?.settings?.chesscom_user;
  const lessons = idx.tracks.flatMap((x) => x.lessons).length;
  const top = w?.weaknesses?.[0];
  const gems = w ? w.brilliant + w.great : 0;

  const next = top
    ? h('a', { class: 'nextstep', href: '#/aprender/licao/' + top.lessons[0].id },
      h('b', {}, 'Próximo passo'), h('span', {}, `${top.title}: faça a lição “${top.lessons[0].title}”.`))
    : h('a', { class: 'nextstep', href: '#/aprender' }, h('b', {}, 'Próximo passo'),
      h('span', {}, t.games ? 'Sem padrão claro de erro. Continue em Aprender.' : 'Jogue ou importe partidas para o sistema conhecer o seu jogo.'));

  const el = h('div', { class: 'learn profile' },
    h('header', { class: 'learnhead' }, h('h1', {}, user || 'Seu perfil'),
      h('p', { class: 'read' }, t.games ? `${plural(t.games, 'partida analisada', 'partidas analisadas')}. ` + (user ? '' : 'Conecte seu usuário do chess.com em Partidas para importar as últimas.') : 'Ainda não há partidas analisadas.')),
    next,
    h('section', { class: 'gsum' },
      h('div', { class: 'statrow wide' }, cell(t.win, 'vitórias'), cell(t.draw, 'empates'), cell(t.loss, 'derrotas'), cell(t.accuracy == null ? '—' : t.accuracy + '%', 'precisão média')),
      h('div', { class: 'statrow wide' }, cell(ps.solved, 'puzzles resolvidos'), cell(`${ps.streak} (${ps.best_streak})`, 'sequência (melhor)'),
        cell(`${lessonsDone()}/${lessons}`, 'lições concluídas'), cell(gems, 'lances brilhantes e ótimos'))),
    weaknessPanel(Promise.resolve(w)),
    t.games && stats.trend.length > 1 ? h('section', {}, h('h3', {}, 'Precisão por partida'), trendChart(stats.trend),
      h('p', { class: 'read' }, `Nos seus lances: ${plural(stats.errors.inaccuracy, 'imprecisão', 'imprecisões')}, ${plural(stats.errors.mistake, 'erro', 'erros')} e ${plural(stats.errors.blunder, 'gafe', 'gafes')}.`)) : null,
    t.games ? h('section', { class: 'gtables' },
      h('div', {}, h('h4', {}, 'Por adversário'), table(stats.opponents.slice(0, 8).map((r) => [r.name + (r.rating ? ' (' + r.rating + ')' : ''), `${r.win}-${r.draw}-${r.loss}`, r.accuracy == null ? '—' : r.accuracy + '%']), ['Adversário', 'V-E-D', 'Precisão'])),
      h('div', {}, h('h4', {}, 'Por abertura'), table(stats.openings.slice(0, 8).map((r) => [r.name, pct(r.win, r.games), r.accuracy == null ? '—' : r.accuracy + '%']), ['Abertura', 'Vitórias', 'Precisão']))) : null);
  return { el, title: 'Perfil' };
}
