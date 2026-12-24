// ICEHOUSE's page code talks to the launcher here: calls go through the launcher's window (icehouse/api.py), which passes
// them to icehouse-engine.exe, and news() asks for what changed. Its own bridge talked to WebView2 directly.
import { receive } from './store.js';

const home = window.parent;
export const api = () => home.pywebview && home.pywebview.api;
let since = 0, timer = 0, asking = false, again = false;

export async function news() {
  if (asking) { again = true; return; }
  asking = true;
  try {
    const m = await api().tools_news(since);
    since = m.seq;
    if (Object.keys(m.slices).length) receive({ seq: m.seq, slices: m.slices });
  } finally {
    asking = false;
    if (again) { again = false; news(); }
  }
}

export async function call(name, ...args) {
  const r = await api().tool(name, args);
  if (r && r.error) home.postMessage({ icehouse: 'say', text: r.error, bad: true }, '*');
  await news();
  return r ? r.result : null;
}

// asks often while the tab is on screen, and not at all while it is hidden
export function watch(on) {
  clearInterval(timer);
  if (!on) return;
  news();
  timer = setInterval(news, 250);
}
