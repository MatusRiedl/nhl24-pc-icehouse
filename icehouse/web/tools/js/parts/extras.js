// The launcher's own tools over the players: trades of several players at once, the check, and Excel.
import { html, cls, useState, useEffect } from '../lib.js';
import { call, api } from '../bridge.js';
import { useSlice } from '../store.js';
import { Button, Modal, Select, Segmented, Checkbox, Empty, Table } from '../ui.js';

export function RosterTools({ s }) {
  const [open, setOpen] = useState('');
  const rail = useSlice('rail'), here = ((rail && rail.rows.find((r) => r.sel)) || {}).id;
  const close = () => setOpen('');
  return html`<span class="xt-tools">
    <${Button} small disabled=${s.busy} onClick=${() => setOpen('trade')} title="Move several players between two teams at once">Trade<//>
    <${Button} small disabled=${s.busy} onClick=${() => setOpen('sheet')} title="Edit the rosters in Excel">Excel<//>
    <${Button} small disabled=${s.busy} onClick=${() => setOpen('check')} title="Look for mistakes: numbers worn twice, too few goalies, full teams">Check<//>
    ${open === 'trade' && html`<${Trade} close=${close} here=${here}/>`}
    ${open === 'sheet' && html`<${Sheet} close=${close}/>`}
    ${open === 'check' && html`<${Check} close=${close}/>`}</span>`;
}

// --- the trade ------------------------------------------------------------------------------------------------------
const FREE = -1;

function Side({ team, teams, other, list, picked, setPicked, onTeam, nums, setNum }) {
  const [find, setFind] = useState('');
  const shown = (list || []).filter((p) => !find || p.name.toLowerCase().includes(find.toLowerCase()));
  return html`<div class="xt-side">
    <${Select} value=${team} options=${teams.map((t) => ({ ...t, disabled: t.value === other }))} onChange=${onTeam}/>
    <input class="field" placeholder="Find a player" value=${find} onInput=${(e) => setFind(e.target.value)}/>
    <div class="xt-list">${!list ? html`<${Empty} small>Reading…<//>` : !shown.length ? html`<${Empty} small>Nobody here.<//>`
      : shown.map((p) => html`<div key=${p.id} class=${cls('xt-man', picked.has(p.id) && 'on')}>
          <${Checkbox} on=${picked.has(p.id)} onChange=${(on) => { const n = new Set(picked); if (on) n.add(p.id); else n.delete(p.id); setPicked(n); }}>
            <span class="xt-pos">${p.pos}</span><span class="xt-num">${p.num ?? ''}</span><span class="xt-name">${p.name}</span><b>${p.ovr}</b><//>
          ${picked.has(p.id) && other !== FREE && html`<input class="field xt-new" placeholder="#" inputmode="numeric" maxlength="2" title="His new number (empty: he keeps his, or gets the nearest free one)"
            value=${nums[p.id] || ''} onInput=${(e) => setNum(p.id, e.target.value.replace(/[^0-9]/g, ''))}/>`}</div>`)}</div>
  </div>`;
}

function Trade({ close, here }) {
  const [teams, setTeams] = useState(null);
  const [at, setAt] = useState([null, null]);
  const [lists, setLists] = useState([null, null]);
  const [picked, setPicked] = useState([new Set(), new Set()]);
  const [nums, setNums] = useState({});
  const [said, setSaid] = useState(null);
  const put = (set, i, v) => set((x) => x.map((old, k) => (k === i ? v : old)));
  const load = async (i, team) => {
    put(setAt, i, team); put(setPicked, i, new Set()); put(setLists, i, null);
    const list = await call('trade_list', team);
    put(setLists, i, list || []);
  };
  useEffect(() => {
    (async () => {
      const all = await call('trade_teams');
      if (!all) { close(); return; }
      const flat = all.flatMap((l) => l.teams.map((t) => ({ value: t.id, label: `${t.name}${l.league === 'NHL' ? '' : ` (${l.league === 'AHL' ? 'AHL' : t.code})`}` })));
      setTeams([...flat, { value: FREE, label: 'Free agents' }]);
      const left = flat.some((t) => t.value === here) ? here : flat[0].value;
      await load(0, left);
      await load(1, flat.find((t) => t.value !== left).value);
    })();
  }, []);
  const count = picked[0].size + picked[1].size;
  const go = async () => {
    const steps = [0, 1].flatMap((i) => [...picked[i]].map((id) => [id, at[1 - i], nums[id] ? Number(nums[id]) : null]));
    const r = await api().tool('trade', [steps]);
    if (r.error) { setSaid({ text: r.error, bad: true }); return; }
    setSaid({ text: r.result }); setNums({});
    await load(0, at[0]); await load(1, at[1]);
  };
  return html`<${Modal} title="Trade players" wide onClose=${close} className="xt-trade"
    buttons=${html`<${Button} big onClick=${close}>Close<//><${Button} kind="primary" big disabled=${!count} onClick=${go}>${count > 1 ? `Move ${count} players` : 'Move player'}<//>`}>
    <p>Tick players on either side. They change teams together, and Save to game writes it.</p>
    ${!teams ? html`<${Empty} small>Reading the teams…<//>` : html`<div class="xt-sides">${[0, 1].map((i) => html`<${Side} key=${i} team=${at[i]} teams=${teams} other=${at[1 - i]}
      list=${lists[i]} picked=${picked[i]} setPicked=${(v) => put(setPicked, i, v)} onTeam=${(t) => load(i, t)} nums=${nums} setNum=${(id, v) => setNums((n) => ({ ...n, [id]: v }))}/>`)}</div>`}
    <div class=${cls('xt-said', said && said.bad && 'bad')} role="status">${said ? said.text : ''}</div>
  <//>`;
}

// --- the check ------------------------------------------------------------------------------------------------------
const Found = ({ list }) => html`<div class="edits-list">${list.map((p, i) => html`<div key=${i} class="item">
  <span class="chip accent">${p.team}</span><span class="main">${p.text}</span>${p.stop && html`<span class="chip xt-stop">Can break the game</span>`}</div>`)}</div>`;

function Check({ close }) {
  const [r, setR] = useState(null);
  useEffect(() => { call('check').then((x) => (x ? setR(x) : close())); }, []);
  return html`<${Modal} title="Roster check" wide onClose=${close} buttons=${html`<${Button} kind="pick" big onClick=${close}>Close<//>`}>
    ${!r ? html`<p>Looking…</p>` : html`
      <p>${r.made.length ? 'Your edits would do this. Change them, or save anyway when it is what you want.'
        : r.edits ? 'Your edits are fine: no number worn twice, no full team, enough players everywhere.' : 'No edits are waiting. The same check runs by itself before every save.'}</p>
      ${r.made.length > 0 && html`<${Found} list=${r.made}/>`}
      ${r.old.length > 0 && html`<div class="edits-kept-title">In your game already</div><${Found} list=${r.old}/>`}
      ${!r.old.length && !r.made.length && html`<p>All NHL and AHL teams are in order.</p>`}`}
  <//>`;
}

// --- Excel ----------------------------------------------------------------------------------------------------------
function Sheet({ close }) {
  const [scope, setScope] = useState('nhl');
  const [busy, setBusy] = useState(false);
  const [r, setR] = useState(null);
  const run = async (fn) => {
    setBusy(true);
    const got = await fn();
    setBusy(false);
    if (got.error) setR({ bad: got.error }); else if (got.path || got.done) setR(got);
  };
  return html`<${Modal} title="Rosters in Excel" wide onClose=${busy ? null : close} buttons=${html`<${Button} big disabled=${busy} onClick=${close}>Close<//>`}>
    <p>Save the rosters as an Excel file, change what you like (names, teams, numbers, ratings, X-Factors, contracts), then bring the file back in.
      Only what you changed becomes an edit, and nothing is in the game until you press Save to game.</p>
    <div class="xt-row"><${Segmented} value=${scope} disabled=${busy} onChange=${setScope}
        options=${[{ value: 'team', label: 'This team' }, { value: 'nhl', label: 'NHL' }, { value: 'all', label: 'NHL and AHL' }]}/>
      <${Button} disabled=${busy} onClick=${() => run(() => api().sheet_save(scope))}>Save as Excel file<//>
      <${Button} kind="primary" disabled=${busy} onClick=${() => run(() => api().sheet_open())}>Bring in a file<//></div>
    <div class=${cls('xt-said', r && r.bad && 'bad')} role="status">${!r ? '' : r.bad ? r.bad : r.path ? `${r.players} players saved in ${r.path}`
      : r.done.players ? `${r.done.players} ${r.done.players === 1 ? 'player' : 'players'} changed. Look at My edits, then press Save to game.` : 'Nothing in the file differs from your roster.'}</div>
    ${r && r.done && r.done.problems.length > 0 && html`<div class="edits-kept-title">Left out</div>
      <div class="edits-list">${r.done.problems.map((t, i) => html`<div key=${i} class="item"><span class="main">${t}</span></div>`)}
        ${r.done.more > 0 && html`<div class="item"><span class="main">And ${r.done.more} more.</span></div>`}</div>`}
  <//>`;
}

// --- the player's own edits, kept for the next update ---------------------------------------------------------------
export function MineList({ m }) {
  if (!m) return null;
  return html`<div class="edits-kept-title">Your saved edits</div>
    <p class="small-note">${m.items.length ? (m.on ? 'A roster update or new ratings can overwrite them. They go back by themselves right after.' : 'They are not put back after an update: the switch on Updates is off.')
      : 'What you save to the game is listed here, and goes back by itself after a roster update.'}</p>
    ${m.items.length > 0 && html`<div class="edits-list kept">${m.items.map((e) => html`<div key=${e.id} class="item">
      <span class="chip accent">${e.code}</span><span class="main">${e.label}</span>
      <${Button} small title="The game keeps it, but the next update may change it" onClick=${() => call('mine_forget', e.id)}>Stop keeping<//></div>`)}</div>`}`;
}
