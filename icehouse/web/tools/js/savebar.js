// The Save bar under Roster and Lines (Puck Peak's layout): My edits (n), what is waiting, Save to game.
// Edits wait in the launcher until Save writes them into all five roster databases of the game (backed up first).
import { html } from './lib.js';
import { call } from './bridge.js';
import { useSlice } from './store.js';
import { Button, Modal, Keycap, Empty } from './ui.js';
import { MineList } from './parts/extras.js';
import { HistoryButton, HistoryWindow } from './parts/history.js';

// what the Roster card has typed and not applied yet: sent along with Save, so Ctrl+S never loses a half-typed edit
export const cardDraft = { current: null };

export function saveRoster() {
  return call('save', cardDraft.current);
}

// s (the `save` slice): {edits_count, edits: [{id, tab, code, label}], edits_open, game, note, button: {text, enabled,
//   why}, undo: {enabled, text}, busy}
export function SaveBar({ s }) {
  if (!s) return html`<div class="savebar card"></div>`;
  return html`<div class="savebar card">
    <${Button} kind=${s.edits_count ? 'gold-line' : 'ghost'} onClick=${() => call('edits_open', true)}>My edits (${s.edits_count})<//>
    <span class="sb-roster" title=${s.note || ''}>
      ${s.edits_count ? html`<span class="unsaved">${s.edits_count} not in the game yet</span>` : 'Everything is in the game'}${s.game ? html` · <b>${s.game}</b>` : ''}</span>
    <span class="sp"></span>
    <${HistoryButton} s=${s}/>
    ${s.undo && html`<${Button} disabled=${!s.undo.enabled || s.busy} onClick=${() => call('undo_saves')}
      title="Put back the roster your game had before the launcher's saves">${s.undo.text}<//>`}
    ${s.edits_count > 0 && html`<${Button} disabled=${s.busy} onClick=${() => call('drop_edits')}>Drop my edits<//>`}
    <${Button} kind="primary" className="go" disabled=${!s.button.enabled || s.busy} onClick=${saveRoster}
      title=${s.button.why || 'Ctrl+S'}>${s.button.text}<//>
    <${Keycap} k="Ctrl+S" title="Ctrl+S saves"/>
  </div>`;
}

// the list behind "My edits (n)": what the next Save writes
export function EditsWindow() {
  const s = useSlice('save'), mine = useSlice('mine');
  if (!s || !s.edits_open) return null;
  const close = () => call('edits_open', false);
  return html`<${Modal} title=${`My edits (${s.edits_count})`} wide onClose=${close}
    buttons=${html`<${Button} kind="pick" big onClick=${close}>Close<//>`}>
    <p>Save to game writes these into all five roster databases of ${s.game || 'your game'} at once, after a backup.
      Until then the game doesn't see them.</p>
    ${s.edits.length === 0 ? html`<${Empty} small>No edits yet. Change a player or a line, press Apply, then come back here.<//>`
      : html`<div class="edits-list">${s.edits.map((e) => html`<div key=${e.id} class="item">
          <span class="chip">${e.tab}</span>${e.code && html`<span class="chip accent">${e.code}</span>`}
          <span class="main">${e.label}</span>
          <${Button} small kind="ghost" onClick=${() => call('edit_remove', e.id)}>Remove<//></div>`)}</div>`}
    <${MineList} m=${mine}/>
  <//>`;
}
