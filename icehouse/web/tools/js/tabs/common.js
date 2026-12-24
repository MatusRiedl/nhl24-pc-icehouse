// Pieces the launcher's own tabs share: a row of settings drawn from the launcher's description of them, checks.
import { html, cls } from '../lib.js';
import { call } from '../bridge.js';
import { Toggle, Segmented, Select } from '../ui.js';

// one setting: {key, label, hint, kind: toggle | seg | select | range, value, options: [{value, label}], min, max, step,
//   disabled, why}; a change goes back as set(key, value)
export function Setting({ it }) {
  const set = (v) => call('set', it.key, v);
  let control = null;
  if (it.kind === 'toggle') control = html`<${Toggle} on=${!!it.value} disabled=${it.disabled} onChange=${set} label=${it.label}/>`;
  else if (it.kind === 'seg') control = html`<${Segmented} options=${it.options} value=${it.value} disabled=${it.disabled} onChange=${set}/>`;
  else if (it.kind === 'select') control = html`<${Select} value=${it.value} options=${it.options} disabled=${it.disabled} onChange=${set}/>`;
  else if (it.kind === 'range') control = html`<span class="lc-range"><input type="range" min=${it.min} max=${it.max} step=${it.step || 1}
      value=${it.value} disabled=${it.disabled} onChange=${(e) => set(Number(e.target.value))}/><b>${it.shown ?? it.value}</b></span>`;
  return html`<div class=${cls('lc-set', it.disabled && 'off')} title=${it.why || ''}>
    <div class="lc-set-text"><span class="lc-set-label">${it.label}</span>${it.hint && html`<span class="lc-set-hint">${it.hint}</span>`}</div>
    <div class="lc-set-ctl">${control}</div>
  </div>`;
}

export function Settings({ items }) {
  return html`<div class="lc-sets">${(items || []).map((it) => html`<${Setting} key=${it.key} it=${it}/>`)}</div>`;
}

// checks: [{label, value, tone: good | bad | caution | idle, tip}]
export function Checks({ checks }) {
  return html`<div class="lc-checks">${(checks || []).map((c) => html`<div key=${c.label} class=${cls('lc-check', c.tone)} title=${c.tip || c.value}>
    <span class="lc-cl">${c.label}</span><span class="lc-cv">${c.value}</span></div>`)}</div>`;
}

// a line of state under a card's title: {text, tone}
export function State({ s }) {
  if (!s || !s.text) return null;
  return html`<div class=${cls('lc-state', s.tone)}>${s.busy && html`<span class="spin"></span>`}<span>${s.text}</span></div>`;
}
