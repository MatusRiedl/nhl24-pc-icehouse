// Updates: today's NHL rosters and lines into the game (every roster file, backed up).
import { html, cls } from '../lib.js';
import { useSlice } from '../store.js';
import { call } from '../bridge.js';
import { Card, Button, Empty, Tag } from '../ui.js';
import { Settings, State } from './common.js';
import { Code } from '../rail.js';

export const tip = 'Check for updates looks at NHL.com and the AHL. Nothing is written until you press Update my game.';

const KIND_TONE = { Trade: 'accent', 'Called up': 'info', 'Sent down': 'info', Number: 'game', Left: 'caution', 'Not in game': 'bad' };

function RosterUpdate({ r }) {
  return html`<${Card} title="Rosters and lines" className=${cls("up-roster", r.rows.length > 0 && "grow")} aside=${r.last}>
    <div class="card-body">
      <${State} s=${r.state}/>
      ${r.checked && html`<div class="up-counts">${r.counts.map((c) => html`<div key=${c.label}><b>${c.value}</b><span>${c.label}</span></div>`)}</div>`}
    </div>
    ${r.rows.length > 0 && html`<div class="card-body scroll up-list">
      ${html`<div class="list">${r.rows.map((x) => html`<div key=${x.id} class=${cls('up-row', x.off && 'off')}>
            <${Tag} tone=${KIND_TONE[x.kind]}>${x.kind}<//>
            <span class="up-name"><b>${x.name}</b><span class="faint">${x.detail}</span></span>
            <span class="up-teams">${x.from && html`<${Code} team=${x.from} small/>`}${x.to && html`<span class="up-arrow">›</span><${Code} team=${x.to} small/>`}</span>
          </div>`)}</div>`}
    </div>`}
    <div class="card-foot">
      <${Button} kind="primary" disabled=${!r.can_apply} onClick=${() => call('update_apply')} title=${r.apply_why || ''}>${r.apply_text}<//>
      <${Button} disabled=${!r.can_check} onClick=${() => call('update_check')}>Check for updates<//>
      <span class="sp"></span>
      <${Settings} items=${r.settings.filter((x) => x.key !== 'up_auto')}/>
    </div>
  <//>`;
}

export default function Updates() {
  const s = useSlice('updates');
  if (!s) return null;
  return html`<div class="lc-stack up-only"><${RosterUpdate} r=${s.roster}/>
    <${Card} title="Your edits stay" className="up-keep"><div class="card-body small-note">${s.keep_note}</div><//>
  </div>`;
}
