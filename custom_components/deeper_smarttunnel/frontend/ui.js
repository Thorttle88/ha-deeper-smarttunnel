// Local keyed DOM updates. Mounted controls own focus, selection and popup state.
// A detached view describes desired data; only changed nodes/properties are patched.
const events = new WeakMap();
const mounted = new WeakMap();
const deferred = new WeakMap();

export const liveNode = (node) => mounted.get(node) || node;

export function listen(node, name, handler) {
  const handlers = events.get(node) || new Map();
  handlers.set(name, handler);
  events.set(node, handlers);
  node.addEventListener(name, handler);
}

function key(node) {
  if (node.nodeType !== Node.ELEMENT_NODE) return null;
  for (const attr of [
    "data-dom-key",
    "data-ui-region",
    "data-table",
    "data-disclosure-scope",
    "data-focus",
    "data-action",
    "data-control",
    "data-column",
  ]) {
    if (node.hasAttribute(attr))
      return `${node.localName}:${attr}:${node.getAttribute(attr)}`;
  }
  return null;
}
function compatible(a, b) {
  return (
    a.nodeType === b.nodeType && a.nodeName === b.nodeName && key(a) === key(b)
  );
}

export function patchChildren(parent, desired) {
  const previous = [...parent.childNodes];
  const used = new Set();
  const pairs = desired.map((fresh) => {
    const old = previous.find((n) => !used.has(n) && compatible(n, fresh));
    if (old) used.add(old);
    return [old, fresh];
  });
  for (const old of previous) if (!used.has(old)) old.remove();
  let cursor = parent.firstChild;
  for (const [old, fresh] of pairs) {
    const node = old ? patchNode(old, fresh) : fresh;
    // Never detach/reinsert a correctly placed control or its ancestor.
    if (node !== cursor) parent.insertBefore(node, cursor);
    cursor = node.nextSibling;
  }
}

export function patchNode(old, fresh) {
  mounted.set(fresh, old);
  if (old.nodeType === Node.TEXT_NODE) {
    if (old.data !== fresh.data) old.data = fresh.data;
    return old;
  }
  if (old.nodeType !== Node.ELEMENT_NODE) return old;
  const focused = old.getRootNode().activeElement === old;
  for (const attr of [...old.attributes]) {
    if (attr.name === "open" && old.localName === "details") continue;
    if (!fresh.hasAttribute(attr.name)) old.removeAttribute(attr.name);
  }
  for (const attr of fresh.attributes) {
    if (attr.name === "open" && old.localName === "details") continue;
    if (old.getAttribute(attr.name) !== attr.value)
      old.setAttribute(attr.name, attr.value);
  }
  for (const [name, handler] of events.get(old) || [])
    old.removeEventListener(name, handler);
  const handlers = events.get(fresh) || new Map();
  for (const [name, handler] of handlers) old.addEventListener(name, handler);
  events.set(old, handlers);

  if (old.localName === "select" && focused) {
    // Native menus may have an uncommitted keyboard selection. Keep the options
    // mounted during interaction; apply a changed option set on the native blur.
    if (!deferred.has(old))
      old.addEventListener("blur", flushSelect, { once: true });
    deferred.set(old, fresh);
    return old;
  }
  if (!["input", "textarea"].includes(old.localName))
    patchChildren(old, [...fresh.childNodes]);
  // Equal values are untouched, preserving the caret. A genuinely changed model
  // (for example an explicit CSV drop) must also update a focused textarea.
  if (
    ["input", "textarea", "select"].includes(old.localName) &&
    old.type !== "file" &&
    old.value !== fresh.value
  )
    old.value = fresh.value;
  if (old.localName === "option" && old.selected !== fresh.selected)
    old.selected = fresh.selected;
  if (old.localName === "input" && old.checked !== fresh.checked)
    old.checked = fresh.checked;
  return old;
}
function flushSelect(event) {
  const node = event.currentTarget,
    fresh = deferred.get(node);
  deferred.delete(node);
  if (fresh && node.isConnected) patchNode(node, fresh);
}
