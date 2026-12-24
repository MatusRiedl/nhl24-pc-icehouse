// ICEHOUSE's Roster, Lines, Ratings and Updates tabs inside the launcher's page. The launcher draws the header, the tabs
// and the status line; it says which tab is on with show(id). After Puck Peak's main.js (MIT, LICENSE-PuckPeak.txt).
import { html, useState, useEffect, cls } from './lib.js';
import { useSlice } from './store.js';
import { call, watch } from './bridge.js';
import { Modal, Button } from './ui.js';
import { Rail } from './rail.js';
import { SaveBar, EditsWindow, saveRoster, cardDraft } from './savebar.js';
import * as roster from './tabs/roster.js';
import * as lines from './tabs/lines.js';
import * as ratings from './tabs/ratings.js';
import * as updates from './tabs/updates.js';

const TABS = { roster, lines, ratings, updates };
const TEAM = ['roster', 'lines'];
let pick = null, first = null;
window.show = (id) => { if (pick) window.ReactDOM.flushSync(() => pick(id)); else first = id; };      // drawn when it returns

class Boundary extends window.React.Component {
  constructor(props) { super(props); this.state = { error: null }; }
  static getDerivedStateFromError(error) { return { error }; }
  render() { return this.state.error ? html`<pre class="tab-error">${String(this.state.error.stack || this.state.error)}</pre>` : this.props.children; }
}

// a question from the tools: {id, title, lines, buttons: [{label, answer, style}]}; Escape answers its plain button
function Question({ q }) {
  if (!q) return null;
  const say = (b) => call('answer', q.id, b.answer);
  const plain = q.buttons.find((b) => b.style === 'plain') || (q.buttons.length === 1 ? q.buttons[0] : null);
  const kinds = { primary: 'primary', danger: 'danger', plain: 'ghost' };
  return html`<${Modal} title=${q.title} onClose=${plain ? () => say(plain) : null}
    buttons=${q.buttons.map((b) => html`<${Button} key=${b.answer} kind=${kinds[b.style] || 'ghost'} big onClick=${() => say(b)}>${b.label}<//>`)}>
    ${q.lines.map((line, i) => html`<p key=${i}>${line}</p>`)}<//>`;
}

const typing = (el) => el && ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName);

function App() {
  const [tab, setTab] = useState(first);
  const status = useSlice('status'), rail = useSlice('rail'), save = useSlice('save'), question = useSlice('question');
  pick = setTab;
  useEffect(() => { watch(!!tab); if (tab) call('tab', tab); }, [tab]);
  useEffect(() => { window.parent.postMessage({ icehouse: 'status', status, tip: tab && TABS[tab].tip }, '*'); }, [status, tab]);
  useEffect(() => {
    const key = (e) => {
      if (e.key === 'F5' || (e.ctrlKey && e.key.toLowerCase() === 'r')) { e.preventDefault(); return; }
      if (!tab || document.querySelector('.modal-back')) return;
      if (TABS[tab].onKey && TABS[tab].onKey(e)) { e.preventDefault(); return; }
      if (e.ctrlKey && e.key.toLowerCase() === 's') {
        e.preventDefault();
        if (TEAM.includes(tab) && ((save && save.button.enabled && !save.busy) || cardDraft.current)) saveRoster();
      } else if (e.altKey && (e.key === 'ArrowUp' || e.key === 'ArrowDown') && TEAM.includes(tab)) {
        e.preventDefault(); call('rail_step', e.key === 'ArrowUp' ? -1 : 1);
      }
    };
    const menu = (e) => { if (!typing(e.target)) e.preventDefault(); };
    window.addEventListener('keydown', key); window.addEventListener('contextmenu', menu);
    return () => { window.removeEventListener('keydown', key); window.removeEventListener('contextmenu', menu); };
  }, [tab, save]);
  if (!tab) return null;
  const Tab = TABS[tab].default, body = html`<${Boundary} key=${tab}><${Tab} active go=${() => {}}/><//>`;
  return html`<div class="app" id="app"><main class="stage">
      ${TEAM.includes(tab) ? html`<section class="pane teamstage"><${Rail} s=${rail}/>
          <div class="tpanes"><div class=${cls('tpane', `tab-${tab}`)}>${body}</div></div><${SaveBar} s=${save}/></section>`
        : html`<section class=${cls('pane', `tab-${tab}`)}>${body}</section>`}
    </main><${EditsWindow}/><${Question} q=${question}/></div>`;
}

window.ReactDOM.flushSync(() => window.ReactDOM.createRoot(document.getElementById('root')).render(html`<${App}/>`));   // show() works from here on
