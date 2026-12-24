// ICEHOUSE's page code talks to the launcher here: calls go through the launcher's window (icehouse/api.py), which passes
// them to icehouse-engine.exe, and news() asks for what changed. Its own bridge talked to WebView2 directly.
import { receive } from './store.js';

const home = window.parent;
export const api = () => home.pywebview && home.pywebview.api;
let since = 0, timer = 0, asking = null, next = null, quiet = 0;

async function ask() {
  const m = await api().tools_news(since);
  since = m.seq;
  const some = Object.keys(m.slices).length > 0;
  if (some) receive({ seq: m.seq, slices: m.slices });
  return some;
}

// what changed up to now is on the page when this ends; true when there was something
export function news() {
  if (!asking) return asking = ask().finally(() => { asking = null; });
  return next = next || asking.catch(() => {}).then(() => { next = null; return news(); });
}

// the helper is still working on a click: look more often for a moment
async function soon() {
  for (let i = 0; i < 8; i++) { await new Promise((done) => setTimeout(done, 50)); if (await news()) return; }
}

export async function call(name, ...args) {
  quiet = Date.now() + 600;                    // its answer is drawn in one go, not in the pieces it is made of
  const r = await api().tool(name, args);
  quiet = 0;
  if (r && r.error) home.postMessage({ icehouse: 'say', text: r.error, bad: true }, '*');
  if (!await news()) soon();
  return r ? r.result : null;
}

// asks often while the tab is on screen, and not at all while it is hidden
export function watch(on) {
  clearInterval(timer);
  if (!on) return;
  news();
  timer = setInterval(() => { if (Date.now() > quiet) news(); }, 250);
}
