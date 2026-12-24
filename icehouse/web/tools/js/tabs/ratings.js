// Ratings: the weekly real-play ratings (this week, its limits, the biggest changes), applied to the game with a backup.
import { html, cls } from '../lib.js';
import { useSlice } from '../store.js';
import { call } from '../bridge.js';
import { Card, Button, TextField, Table, Empty, Toggle, Segmented } from '../ui.js';
import { Settings, State } from './common.js';
import { Code } from '../rail.js';

export const tip = 'Work out this week from real NHL games. Nothing goes into your game until you press Apply.';

const COLUMNS = [
  { key: 'pos', label: 'Pos', width: '44px', align: 'm' },
  { key: 'name', label: 'Player', width: 'minmax(140px, 2fr)', bold: true },
  { key: 'team', label: 'Team', width: '56px', sort: (r) => r.team && r.team.code, cell: (r) => html`<${Code} team=${r.team} small/>` },
  { key: 'from', label: 'Was', width: '48px', align: 'r', num: true },
  { key: 'to', label: 'Now', width: '48px', align: 'r', num: true, cell: (r) => html`<span class="ovr">${r.to}</span>` },
  { key: 'delta', label: '+/-', width: '52px', align: 'r', num: true,
    cell: (r) => html`<span class=${cls('rt-delta', r.delta > 0 ? 'up' : r.delta < 0 ? 'down' : '')}>${r.delta > 0 ? '+' : ''}${r.delta}</span>` },
  { key: 'why', label: 'Why', width: 'minmax(160px, 3fr)', cell: (r) => html`<span class="faint" title=${r.why}>${r.why}</span>` },
];

const XCOLUMNS = [
  { key: 'gained', label: '', width: '28px', align: 'm', sort: (r) => (r.gained ? 1 : 0),
    cell: (r) => html`<span class=${cls('rt-delta', r.gained ? 'up' : 'down')}>${r.gained ? '+' : '−'}</span>` },
  { key: 'name', label: 'Player', width: 'minmax(130px, 2fr)', bold: true },
  { key: 'team', label: 'Team', width: '56px', sort: (r) => r.team && r.team.code, cell: (r) => html`<${Code} team=${r.team} small/>` },
  { key: 'ability', label: 'X-Factor', width: 'minmax(110px, 1.4fr)' },
  { key: 'kind', label: 'Kind', width: '84px' },
  { key: 'stat', label: 'Stat behind it', width: 'minmax(180px, 3fr)', cell: (r) => html`<span class="faint" title=${r.stat}>${r.stat}</span>` },
];

export default function Ratings() {
  const s = useSlice('ratings');
  if (!s) return null;
  return html`<div class="columns rt-cols">
    <div class="lc-stack">
      <${Card} title="This week" className="rt-week" aside=${s.week && s.week.date}>
        <div class="card-body">
          <div class="rt-big">
            <div><b>${s.week ? s.week.players : '–'}</b><span>players rated</span></div>
            <div><b>${s.week ? s.week.changed : '–'}</b><span>changed</span></div>
          </div>
          <${State} s=${s.state}/>
          ${s.warn && html`<div class="note caution">${s.warn}</div>`}
        </div>
        <div class="card-foot">
          <${Button} kind="primary" disabled=${!s.can_apply} onClick=${() => call('ratings_apply')} title=${s.apply_why || ''}>Apply to my game<//>
          <${Button} disabled=${!s.can_build} onClick=${() => call('ratings_build')}>Work out this week<//>
          <${Button} kind="ghost" disabled=${!s.can_undo} onClick=${() => call('ratings_undo')}>Put back the game's roster<//>
        </div>
      <//>
      <${Card} title="How ratings move" className="rt-how">
        <div class="card-body scroll"><${Settings} items=${s.settings.filter((x) => x.key !== 'rt_auto')}/>
          <${Toggle} on=${!!s.leave_x} onChange=${(v) => call('ratings_xf', v)}>Leave X-Factors alone<//>
          <div class="lc-set"><div class="lc-set-text"><span class="lc-set-label">X-Factor changes per week: ${s.x_cap < 0 ? 'All' : s.x_cap}</span></div>
            <div class="lc-set-ctl"><${Segmented} options=${s.x_caps} value=${s.x_cap} disabled=${s.leave_x} onChange=${(v) => call('ratings_xcap', v)}/></div></div>
          ${s.x_note && html`<div class="faint">${s.x_note}</div>`}
        </div>
      <//>
    </div>
    <div class="lc-stack">
    <${Card} title="Biggest changes" className="rt-changes tab-ratings-find" aside=${s.changes.length ? `${s.changes.length} shown` : ''}>
      <div class="ro-find"><${TextField} className="ro-search" value=${s.query} placeholder="Find a player" delay=${200}
        onChange=${(t) => call('ratings_search', t)}/></div>
      <div class="card-body fill ro-table">
        ${s.changes.length === 0 ? html`<${Empty}>${s.week ? 'Nobody moved this week.' : 'No week worked out yet.'}<//>`
          : html`<${Table} columns=${COLUMNS} rows=${s.changes} sel=${s.sel} onPick=${(r) => call('ratings_pick', r.id)} empty="Nobody found."/>`}
      </div>
    <//>
    ${s.detail && html`<${Card} title=${`${s.detail.name} · ${s.detail.pos} · ${s.detail.ovr}`} className="rt-adv" aside=${html`<${Code} team=${s.detail.team} small/>`}>
      <div class="card-body">
        <div class="lc-checks">${s.detail.stats.map((x) => html`<div key=${x.label} class="lc-check idle"><span class="lc-cl">${x.label}</span><span class="lc-cv">${x.value}</span></div>`)}</div>
        ${s.detail.xf.length > 0 && html`<div class="faint">X-Factors: ${s.detail.xf.join(', ')}</div>`}
      </div>
    <//>`}
    <${Card} title="X-Factors this week" className="rt-xf" aside=${(s.xfactors || []).length ? `${s.xfactors.length} changes` : ''}>
      <div class="card-body fill ro-table">
        ${(s.xfactors || []).length === 0 ? html`<${Empty}>${s.leave_x ? 'X-Factors are left alone.' : 'No X-Factor gained or lost this week.'}<//>`
          : html`<${Table} columns=${XCOLUMNS} rows=${s.xfactors} empty="Nobody found."/>`}
      </div>
    <//>
    </div>
  </div>`;
}
