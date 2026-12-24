// Roster: find a player, the team's players, the picked player's card (Apply, Undo my edit), and the windows
// Face & type... and Equipment... (roster-face.js, roster-gear.js). Python holds the roster; what is typed on the card
// stays here until Apply, Enter, Save or a pick of another player sends it along (cardDraft).
import { html, cls, useState, useEffect, useRef, Fragment } from '../lib.js';
import { useSlice } from '../store.js';
import { call } from '../bridge.js';
import { Card, Button, Table, TextField, Segmented, Select, Empty, Tag, money } from '../ui.js';
import { Code } from '../rail.js';
import { cardDraft } from '../savebar.js';
import { PortraitTools } from '../parts/portrait.js';
import { AddPlayerButton, AddPlayerWindow } from '../parts/newplayer.js';
import { Gear } from '../parts/gear.js';
import { StatCard } from '../parts/statcard.js';
import { RosterTools } from '../parts/extras.js';

export const tip = 'Pick a player, change his card, then Apply. Ctrl+F finds a player. Save to game writes all five roster files.';   // Alt+Up / Down: the rail's title

// Ctrl+F: the search field
export function onKey(e) {
  if (!(e.ctrlKey && !e.altKey && e.key.toLowerCase() === 'f')) return false;
  const box = document.querySelector('.tab-roster .ro-search');
  if (!box || box.offsetParent === null) return false;
  box.focus();
  box.select();
  return true;
}

// --- the players --------------------------------------------------------------------------------------------------
const POS_ORDER = { C: 0, LW: 1, RW: 2, D: 3, G: 4 };
const COL = {
  pos: { key: 'pos', label: 'Pos', width: '44px', align: 'm', sort: (r) => POS_ORDER[r.pos] },
  num: { key: 'num', label: '#', width: '34px', align: 'r', num: true },
  name: { key: 'name', label: 'Name', width: 'minmax(120px, 2fr)', bold: true,
    cell: (r) => html`<span class="ro-nm">${r.name}</span>${r.cap && html`<span class="ro-letter">${r.cap}</span>`}${r.tag === 'edited'
      && html`<i class="ro-dot" title=${r.note}></i>`}${r.copy && html`<span class="ro-copy" title=${r.copy.tip}>${r.copy.text}</span>`}` },
  team: { key: 'team', label: 'Team', width: '52px', sort: (r) => r.team && r.team.code,
    cell: (r) => html`<span title=${r.team ? r.team.name : ''}><${Code} team=${r.team} small/></span>` },
  age: { key: 'age', label: 'Age', width: '40px', align: 'r', num: true },
  shoots: { key: 'shoots', label: 'Shoots', width: '54px', align: 'm' },
  nat: { key: 'nat', label: 'Country', width: 'minmax(72px, 1fr)' },
  type: { key: 'type', label: 'Type', width: '46px', align: 'm', title: 'Player type' },
  ovr: { key: 'ovr', label: 'OVR', width: '44px', align: 'r', num: true, cell: (r) => html`<span class="ovr">${r.ovr}</span>` },
  salary: { key: 'salary', label: 'Cap hit', width: '84px', align: 'r', num: true, cell: (r) => (r.salary ? money(r.salary) : '') },
  note: { key: 'note', label: 'Change', width: 'minmax(96px, 1.3fr)', cell: (r) => html`<span class="ro-note" title=${r.note}>${r.note}</span>` },
};
// the columns that fit the table's width (the edited mark stays on the name when Change does not fit)
// (narrow first drops Shoots and Country, then Change, then Type; Cap hit stays longest)
function columnsFor(width, searching, notes, rows) {
  const has = (k) => rows.some((r) => r[k] != null && r[k] !== '');
  const wide = width >= 780, mid = width >= 600, type = width >= 520, small = width >= 420;
  const keys = ['pos', 'num', 'name', searching && 'team', has('age') && (small || !searching) && 'age', mid && 'shoots', 
    has('type') && type && 'type', 'ovr', notes && mid && 'note'].filter(Boolean);
  return keys.map((k) => COL[k]);
}

function useWidth() {
  const box = useRef(null);
  const [width, setWidth] = useState(900);
  useEffect(() => {
    const watch = new ResizeObserver(() => { if (box.current && box.current.offsetWidth) setWidth(box.current.offsetWidth); });
    watch.observe(box.current);
    return () => watch.disconnect();
  }, []);
  return [box, width];
}

// the search ("Find a player": every league), then the team's players or what was found
function Players({ s, onPick }) {
  const [box, width] = useWidth();
  const notes = s.rows.some((r) => r.note);
  const columns = columnsFor(width, s.searching, notes, s.rows);
  return html`<${Card} title=${s.title} className="ro-players"
      aside=${html`${!s.searching && html`<${Code} team=${s.team} small/>`}<span>${s.count}</span>`}>
    <div class="ro-find">
      <${TextField} className="ro-search" value=${s.query} placeholder="Find a player" delay=${220} disabled=${s.busy}
        onChange=${(t) => call('roster_search', t)}/>
      ${s.searching && html`<${Button} small onClick=${() => call('roster_search', '')}>Show the team<//>`}
      <${RosterTools} s=${s}/>
      <${AddPlayerButton} s=${s}/>
      ${s.note && html`<span class="ro-teamnote" title=${s.note}>${s.note}</span>`}
    </div>
    <div class="card-body fill ro-table" ref=${box}>
      <${Table} columns=${columns} rows=${s.rows} sel=${s.selected} onPick=${(r) => onPick(r.id)} empty=${s.empty}/>
    </div>
  <//>`;
}

// --- the card -----------------------------------------------------------------------------------------------------
// NHL 24 keeps height in inches and weight in pounds
const feet = (inches) => { const n = Math.round(Number(inches)); return Number.isFinite(n) && n > 0 ? `${Math.floor(n / 12)}'${n % 12}" · ${Math.round(n * 2.54)} cm` : ''; };
const kilos = (lbs) => { const n = Math.round(Number(lbs) / 2.20462); return Number.isFinite(n) && n > 0 ? `${n} kg` : ''; };
const digits = (text) => String(text).replace(/[^0-9]/g, '');

// typed, not applied yet: differs from his card
const typedHere = (form, c, k) => form[k] != null && String(form[k]) !== String(c.values[k] ?? '');
const typedRating = (form, c, k) => form.ratings && form.ratings[k] != null && String(form.ratings[k]) !== String(c.values.ratings[k]);

// one row of the card: the label, the control, a note right of it, what is wrong under it
function Row({ label, k, c, form, edited, children, aside }) {
  const problem = c.problems.find((p) => p.key === k);
  return html`<div class=${cls('ro-row', problem && 'bad', !problem && typedHere(form, c, k) && 'typed')}>
    <span class="ro-lab">${label}${edited.has(k) && html`<i class="ro-dot" title="Applied, not saved yet"></i>`}</span>
    <span class="ro-ctl">${children}</span>
    ${aside != null && html`<span class="ro-aside">${aside}</span>`}
    ${problem && html`<span class="ro-problem">${problem.text}</span>`}
  </div>`;
}

function Input({ k, form, set, off, numeric, placeholder }) {
  return html`<input class="field" data-k=${k} value=${form[k] == null ? '' : form[k]} disabled=${off} spellcheck="false"
    inputmode=${numeric ? 'numeric' : undefined} placeholder=${placeholder}
    onInput=${(e) => set(k, numeric ? digits(e.target.value) : e.target.value)}/>`;
}

function Summary({ c }) {
  return html`<div class="ro-sum">${c.summary.slice(1).map((x) => html`<div key=${x.label} class="ro-bar">
    <span>${x.label}</span><span class="ro-track"><i style=${{ width: `${x.value}%` }}></i></span><b>${x.value}</b>
  </div>`)}</div>`;
}

function PlayerCard({ s, c, form, set, setRating, dirty, onApply, onUndo }) {
  const body = useRef(null);
  const problems = c ? c.problems.map((p) => p.key).join(' ') : '';
  // what is wrong comes into view (Apply, Enter, Save)
  useEffect(() => {
    const el = body.current && body.current.querySelector('.ro-row.bad, .ro-rt.bad, .ro-problem-block');
    if (!el) return;
    const box = body.current.getBoundingClientRect(), at = el.getBoundingClientRect();
    if (at.top < box.top || at.bottom > box.bottom) body.current.scrollTop += at.top - box.top - 8;
  }, [problems]);
  if (!c) {
    return html`<${Card} title="Player" className="ro-card">
      <div class="card-body fill"><${Empty}>${s.card_why || (s.rows.length ? 'Pick a player in the list to see his card.' : '')}<//></div><//>`;
  }
  const off = c.busy;
  const edited = new Set(c.edited);
  const head = c.team ? c.team.colours[0] : '#45484C';
  const ratingProblem = c.problems.filter((p) => p.key.startsWith('ratings.') || p.key === 'ovr');
  const from = c.country;
  const status = dirty ? html`<span class="pill" title="Press Apply or Enter">not applied</span>`
    : c.edited.length ? html`<span class="ro-unsaved" title="Applied. Save writes it to the roster.">edited</span>` : '';
  return html`<${Card} title=${c.title} className="ro-card" aside=${status}>
    <div class="card-body scroll ro-card-body" key=${c.key} ref=${body}
      onKeyDown=${(e) => { if (e.key === 'Enter' && e.target.tagName === 'INPUT') { e.preventDefault(); onApply(); } }}>
      <div class="ro-hero">
        <div class="ro-photo ro-portrait" title=${c.portrait ? `In-game portrait ${c.portrait_note}` : c.portrait === '' ? 'The game has no portrait for him' : 'Loading the portrait'}>
          <div class="ro-photo-pic">${c.portrait ? html`<img src=${c.portrait} alt=""/>` : html`<span>${c.portrait === '' ? 'No portrait' : '…'}</span>`}</div></div>
        <div class="ro-ovr" style=${{ '--team': head }}><b>${c.ovr}</b><span>OVR</span></div>
        <div class="ro-who">
          <div class="ro-sub ro-strong">${c.note}</div>
          <div class="ro-sub">${[c.age != null && `${c.age} years`, from, c.born].filter(Boolean).join(' · ')}</div>
          <div class="ro-sub ro-teamline">${c.team && html`<${Code} team=${c.team} small/>`}<span>${c.free_agent ? 'Free agent' : c.team ? c.team.name : ''}</span></div>
        </div>
      </div>
      ${c.copy_note && html`<div class="small-note ro-copy-note">${c.copy_note}</div>`}
      <${PortraitTools} c=${c} off=${off}/>
      <${Summary} c=${c}/>
      <${StatCard} c=${c}/>
      <div class="ro-sec caps">Player</div>
      <div class="ro-form">
        <${Row} label="First name" k="first" c=${c} form=${form} edited=${edited}><${Input} k="first" form=${form} set=${set} off=${off}/><//>
        <${Row} label="Last name" k="last" c=${c} form=${form} edited=${edited}><${Input} k="last" form=${form} set=${set} off=${off}/><//>
        <${Row} label="Number" k="num" c=${c} form=${form} edited=${edited}><${Input} k="num" form=${form} set=${set} off=${off} numeric/><//>
        <${Row} label="Position" k="pos" c=${c} form=${form} edited=${edited}>
          <${Select} value=${form.pos} disabled=${off || c.goalie} options=${c.choices.positions.map((p) => ({ value: p, label: p }))}
            title=${c.goalie ? 'A goalie stays a goalie.' : 'A skater cannot become a goalie.'} onChange=${(v) => set('pos', v)}/><//>
        <${Row} label=${c.goalie ? 'Catches' : 'Shoots'} k="shoots" c=${c} form=${form} edited=${edited}>
          <${Segmented} className="ro-seg" value=${form.shoots} disabled=${off}
            options=${[{ value: 'L', label: 'Left' }, { value: 'R', label: 'Right' }]} onChange=${(v) => set('shoots', v)}/><//>
        <${Row} label="Letter" k="captain" c=${c} form=${form} edited=${edited}>
          <${Segmented} className="ro-seg" value=${Number(form.captain) || 0} disabled=${off || !!c.locked.captain}
            options=${c.choices.letters.map(([value, label]) => ({ value, label, title: c.locked.captain || undefined }))}
            onChange=${(v) => set('captain', v)}/><//>
        <${Row} label="Height (in)" k="height" c=${c} form=${form} edited=${edited} aside=${feet(form.height)}>
          <${Input} k="height" form=${form} set=${set} off=${off} numeric/><//>
        <${Row} label="Weight (lbs)" k="weight" c=${c} form=${form} edited=${edited} aside=${kilos(form.weight)}>
          <${Input} k="weight" form=${form} set=${set} off=${off} numeric/><//>
        ${!c.goalie && html`<${Row} label="2nd position" k="pos2" c=${c} form=${form} edited=${edited}>
          <${Select} value=${form.pos2 || ''} disabled=${off} options=${[{ value: '', label: 'None' }, ...c.choices.positions.filter((p) => p !== form.pos).map((p) => ({ value: p, label: p }))]}
            onChange=${(v) => set('pos2', v)}/><//>`}
        ${c.has.nick && html`<${Row} label="Nickname" k="nick" c=${c} form=${form} edited=${edited}><${Input} k="nick" form=${form} set=${set} off=${off}/><//>`}
        ${c.has.birthplace && html`<${Row} label="Birthplace" k="birthplace" c=${c} form=${form} edited=${edited}><${Input} k="birthplace" form=${form} set=${set} off=${off}/><//>`}
      </div>

      ${c.has.xf && html`<div class="ro-sec caps">X-Factors <span class="faint">${['xz', 'xs1', 'xs2', 'xs3', 'xs4', 'xs5'].filter((k) => form[k] != null && String(form[k]) !== '0').length} of 6</span></div>
      <div class="ro-form ro-xf">${['xz', 'xs1', 'xs2', 'xs3', 'xs4', 'xs5'].filter((k) => c.values[k] != null).map((k, i) => html`<${Row} key=${k}
          label=${k === 'xz' ? html`<span class="ro-xf-zone">Zone</span>` : html`<span class="ro-xf-star">Superstar ${i}</span>`} k=${k} c=${c} form=${form} edited=${edited}>
          <${Select} value=${String(form[k] ?? '0')} disabled=${off} options=${c.xfactors.abilities} onChange=${(v) => set(k, v)}
            title=${(c.xfactors.abilities.find((a) => a.value === String(form[k])) || {}).hint || ''}/><//>`)}</div>`}

      <${Move} c=${c} off=${off}/>

      <div class="ro-sec caps">Ratings <span class="faint">0-99</span></div>
      ${ratingProblem.length > 0 && html`<div class="ro-problem ro-problem-block">${ratingProblem.map((p) => p.text).join(' ')}</div>`}
      <div class="ro-form ro-ovr-box">
        <label class=${cls('ro-rt', ratingProblem.some((p) => p.key === 'ovr') ? 'bad' : (form.ovr != null && String(form.ovr) !== String(c.ovr)) && 'typed')}>
          <span title="The overall the game shows for him">Overall</span>
          <input class="field" data-k="ovr" inputmode="numeric" maxlength="2" disabled=${off}
            value=${form.ovr ?? ''} onInput=${(e) => set('ovr', digits(e.target.value))}/></label>
      </div>
      ${c.rating_groups.map((g) => html`<${Fragment} key=${g.title}>
        <div class="ro-group">${g.title}</div>
        <div class="ro-ratings">${g.items.map(([k, label]) => html`<label key=${k}
            class=${cls('ro-rt', ratingProblem.some((p) => p.key === `ratings.${k}`) ? 'bad' : typedRating(form, c, k) && 'typed')}>
          <span title=${label}>${label}${edited.has(`ratings.${k}`) && html`<i class="ro-dot"></i>`}</span>
          <input class="field" data-k=${`ratings.${k}`} inputmode="numeric" maxlength="2" disabled=${off}
            value=${(form.ratings || {})[k] ?? ''} onInput=${(e) => setRating(k, digits(e.target.value))}/></label>`)}
        </div><//>`)}

      <${Gear} c=${c} form=${form} set=${set} edited=${edited} off=${off}/>

      ${c.more.map((g) => html`<${Fragment} key=${g.title}>
        <div class="ro-sec caps">${g.title}</div>
        <div class="ro-form">${g.items.map((it) => html`<${Row} key=${it.key} label=${it.label} k=${it.key} c=${c} form=${form} edited=${edited}
            aside=${it.step > 1 && form[it.key] ? money(Number(form[it.key]) / 1e6) : null}>
          ${it.kind === 'bool' ? html`<${Segmented} className="ro-seg" value=${String(form[it.key] ?? '0')} disabled=${off}
                options=${[{ value: '1', label: 'Yes' }, { value: '0', label: 'No' }]} onChange=${(v) => set(it.key, v)}/>`
            : it.choices ? html`<${Select} value=${String(form[it.key] ?? '')} disabled=${off} options=${it.choices} onChange=${(v) => set(it.key, v)}/>`
            : html`<${Input} k=${it.key} form=${form} set=${set} off=${off} numeric=${it.kind !== 'text'} placeholder=${it.kind !== 'text' ? `${it.min}-${it.max}` : ''}/>`}
        <//>`)}</div><//>`)}
    </div>
    <div class="card-foot ro-foot">
      <${Button} kind="primary" className="ro-apply" disabled=${off || !dirty} onClick=${onApply}>Apply<//>
      <${Button} className="ro-undo" disabled=${off || !(dirty || c.can_undo)} onClick=${onUndo}
        title=${dirty ? 'Forget what you typed' : c.undo_label}>Undo my edit<//>
      <span class="sp"></span>
      <span class="ro-enter faint">Enter applies</span>
    </div>
  <//>`;
}

// moving him: another team or free agency, written with the next Save (both teams get new lines)
function Move({ c, off }) {
  const [to, setTo] = useState('');
  const [num, setNum] = useState('');
  useEffect(() => { setTo(''); setNum(''); }, [c.id]);
  return html`<div class="ro-sec caps">Team</div>
    <div class="ro-form ro-move">
      ${c.move ? html`<div class="ro-move-now"><span>Moves <b>${c.move}</b> when you save.</span>
          <${Button} disabled=${off} onClick=${() => call('roster_move_cancel', c.id)}>Cancel move<//></div>`
        : html`<div class="ro-move-row">
          <${Select} value=${to} disabled=${off} options=${[{ value: '', label: 'Trade, sign or release…' }, ...c.move_teams]} onChange=${setTo}/>
          <input class="field ro-move-num" value=${num} placeholder="#" inputmode="numeric" maxlength="2" disabled=${off || to === '' || to === '-1'}
            title="His number there (empty keeps his)" onInput=${(e) => setNum(digits(e.target.value))}/>
          <${Button} disabled=${off || to === ''} onClick=${() => call('roster_move', c.id, Number(to), to === '-1' ? '' : num)}>Move<//>
        </div>`}
    </div>`;
}

// --- the tab ------------------------------------------------------------------------------------------------------
// only what differs from the card goes back: a value the game has and ICEHOUSE's check refuses must not stop another edit
const changes = (c, form) => {
  const out = {};
  Object.keys(form).forEach((k) => { if (k !== 'ratings' && String(form[k] ?? '') !== String((k === 'ovr' ? c.ovr : c.values[k]) ?? '')) out[k] = form[k]; });
  const r = Object.fromEntries(Object.entries(form.ratings || {}).filter(([k, v]) => String(v) !== String(c.values.ratings[k])));
  return Object.keys(r).length ? { ...out, ratings: r } : out;
};
const startForm = (c) => (c ? { ...c.values, ovr: c.ovr, ...(c.typed || {}), ratings:{ ...c.values.ratings, ...((c.typed || {}).ratings || {}) } } : {});

export default function Roster({ go }) {
  const s = useSlice('roster');
  const c = useSlice('roster_card');
  const [form, setForm] = useState({});
  const [dirty, setDirty] = useState(false);
  const was = useRef({ id: null, form: {}, dirty: false });
  const key = c ? c.key : null;

  // a card filled again by Python: what was typed was applied or dropped there. Another player now (the rail moved
  // on): what was typed on the last one goes to Python to keep (it keeps only what differs from his card).
  useEffect(() => {
    const old = was.current;
    if (old.dirty && old.id != null && (!c || old.id !== c.id)) call('roster_keep', old.id, old.form);
    setForm(startForm(c));
    setDirty(!!(c && c.typed));
  }, [key]);
  useEffect(() => { was.current = { id: c ? c.id : null, form: c ? changes(c, form) : {}, dirty }; });

  const draft = dirty && c ? { id: c.id, values: changes(c, form) } : null;
  cardDraft.current = draft;

  const set = (k, v) => { setForm((f) => ({ ...f, [k]: v })); setDirty(true); };
  const setRating = (k, v) => { setForm((f) => ({ ...f, ratings: { ...(f.ratings || {}), [k]: v } })); setDirty(true); };
  const apply = () => { if (dirty) call('roster_apply', changes(c, form)); };
  const undo = () => call('roster_undo', dirty ? 'typed' : 'applied');
  const pick = (id) => (!c || id !== c.id ? call('roster_player', id, draft) : null);

  if (!s) return null;
  if (!s.loaded) {
    return html`<${Card} title="Roster" className="ro-none"><div class="card-body fill ro-none-body">
      <div class="ro-none-box">${/^Reading/.test(s.why || 'Reading') && html`<span class="spin" role="progressbar" aria-label="Reading"></span>`}<b>${s.why || 'Reading the roster…'}</b>
        ${s.can_play_tab && html`<${Button} kind="primary" onClick=${() => go('play')}>Go to Play<//>`}</div></div><//>`;
  }
  return html`<div class=${cls('ro-tab', s.busy && 'busy')}>
    <${Players} s=${s} onPick=${pick}/>
    <${AddPlayerWindow}/>
    <${PlayerCard} s=${s} c=${c} form=${form} set=${set} setRating=${setRating} dirty=${dirty} onApply=${apply} onUndo=${undo}/>
  </div>`;
}
