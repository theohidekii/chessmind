// The live app state pushed by the server (server-sent events). Pages subscribe to it.
let state = null;
const subs = new Set();

export const store = {
  get state() { return state; },
  update(next) {
    state = next;
    for (const fn of [...subs]) fn(state);
  },
  subscribe(fn, { immediate = true } = {}) {
    subs.add(fn);
    if (immediate && state) fn(state);
    return () => subs.delete(fn);
  },
};
