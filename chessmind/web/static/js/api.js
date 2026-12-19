// Talks to the local server. The session token comes with the page (a <meta> tag).
const TOKEN = document.querySelector('meta[name="token"]')?.content || '';

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

async function call(method, path, body) {
  const res = await fetch(path, {
    method,
    headers: { 'X-Token': TOKEN, 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  let data = {};
  try { data = await res.json(); } catch { /* empty body */ }
  if (!res.ok) throw new ApiError(res.status, data.error || 'Algo deu errado.');
  return data;
}

const legalCache = new Map();

export const api = {
  get: (path) => call('GET', path),
  post: (path, body = {}) => call('POST', path, body),
  async legal(fen) {
    if (!legalCache.has(fen)) {
      legalCache.set(fen, await call('GET', '/api/legal?fen=' + encodeURIComponent(fen)));
      if (legalCache.size > 200) legalCache.delete(legalCache.keys().next().value);
    }
    return legalCache.get(fen);
  },
  apply: (fen, uci) => call('POST', '/api/apply', { fen, uci }),
  line: (fen, sans) => call('POST', '/api/line', { fen, sans }),
};

/** Server-sent events: the live state, toasts and installation progress. */
export function connectEvents(handlers) {
  const es = new EventSource('/api/events?t=' + encodeURIComponent(TOKEN));
  for (const [name, fn] of Object.entries(handlers)) {
    es.addEventListener(name, (e) => fn(JSON.parse(e.data)));
  }
  es.onerror = () => handlers.offline?.();
  es.onopen = () => handlers.online?.();
  return es;
}
