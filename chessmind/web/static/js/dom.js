// Tiny DOM helpers: h() builds elements, so no user text is ever parsed as HTML.
export function h(tag, props = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') node.className = v;
    else if (k === 'text') node.textContent = v;
    else if (k === 'on') for (const [ev, fn] of Object.entries(v)) node.addEventListener(ev, fn);
    else if (k === 'style' && typeof v === 'object') Object.assign(node.style, v);
    else if (k === 'dataset') Object.assign(node.dataset, v);
    else if (k in node && k !== 'list' && typeof v !== 'string') node[k] = v;
    else node.setAttribute(k, v === true ? '' : v);
  }
  append(node, kids);
  return node;
}

export function append(node, kids) {
  for (const kid of kids.flat(Infinity)) {
    if (kid === null || kid === undefined || kid === false) continue;
    node.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return node;
}

export function clear(node) { node.textContent = ''; return node; }

/** Switch with a label and an optional hint line. */
export function toggle({ label, hint, checked, onChange, warn = false, disabled = false }) {
  const input = h('input', { type: 'checkbox', checked: !!checked, disabled });
  input.addEventListener('change', () => onChange(input.checked, input));
  const node = h('label', { class: 'switch' + (warn ? ' warn' : '') }, input, h('span', { class: 'track' }),
    h('span', { class: 'lbl' }, label, hint ? h('span', { class: 'hint' }, hint) : null));
  node.input = input;
  return node;
}

/** Segmented control: options = [{value, label}]. */
export function segmented({ options, value, onChange, label }) {
  const node = h('div', { class: 'seg', role: 'group', 'aria-label': label || '' });
  const buttons = options.map((o) => {
    const b = h('button', { type: 'button', 'aria-pressed': String(o.value === value) }, o.label);
    b.addEventListener('click', () => onChange(o.value));
    return b;
  });
  append(node, buttons);
  node.set = (v) => buttons.forEach((b, i) => b.setAttribute('aria-pressed', String(options[i].value === v)));
  return node;
}
