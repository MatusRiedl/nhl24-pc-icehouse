// Stands in for app.js: like the launcher it draws the whole page anew after each click, a moment later.
const P = "@PAGES@", TOOLS = "@TOOLS@", $ = (s) => document.querySelector(s), ORDER = ['play', 'roster', 'lines', 'ratings', 'gfx', 'ctl', 'updates'];
const model = {}; for (const k in P) { model[k] = document.createElement('template'); model[k].innerHTML = P[k]; }
let tab = 'play', timer = 0; const frame = $('#tools'); frame.srcdoc = TOOLS;
const tell = (m) => frame.contentWindow.postMessage(m, '*'); let last = null;
frame.onload = () => { if (last) tell({ motion: last }); if (!model[tab] || tab === 'updates') tell({ page: tab }); };
function draw() {
  const tools = ['roster', 'lines', 'ratings'].includes(tab), w = $('.work'); w.classList.toggle('tools', tools); w.classList.toggle('split', tab === 'updates');
  if (tools || tab === 'updates') tell({ page: shown === tab ? '' : tab }); shown = tab;
  const keep = $('#main').dataset.tab === tab ? [...document.querySelectorAll('main .scroll')].map((x) => x.scrollTop) : [];
  $('#tabs').innerHTML = [...document.querySelectorAll('.tab')].map((b) => `<button class="tab${b.dataset.go === tab ? ' on' : ''}" role="tab" aria-selected="${b.dataset.go === tab}" data-go="${b.dataset.go}">${b.textContent}</button>`).join('');
  $('#main').innerHTML = model[tab] ? model[tab].innerHTML : ''; $('#main').dataset.tab = tab;
  document.querySelectorAll('main .scroll').forEach((x, i) => { x.scrollTop = keep[i] || 0; });
}
let shown = 'play';
const say = (t) => { const s = $('#status'); s.innerHTML = `<span class="ok">${t}</span>`; clearTimeout(timer); timer = setTimeout(() => { s.innerHTML = '<b class="ok">✓ Ready to play</b>'; }, 2500); };
const later = () => setTimeout(draw, 45);   // about what a click takes in the launcher
const same = (t) => { const list = [...document.querySelectorAll('#main button')]; return model[tab].content.querySelectorAll('button')[list.indexOf(t)]; };
function box(title, body, main) { $('#modal').innerHTML = `<section class="card box" role="dialog" aria-modal="true" aria-label="${title}"><div class="head"><h2>${title}</h2></div><p>${body}</p><div class="foot">${main}<button class="btn push" data-close>Close</button></div></section>`; $('#modal').hidden = false; }
const PLAY = $('#play').innerHTML;
addEventListener('click', (e) => {
  if (e.target.id === 'modal') { $('#modal').hidden = true; return; }
  const t = e.target.closest('button'); if (!t || t.disabled) return; const d = t.dataset;
  if (t.id === 'play') { t.disabled = true; let n = 0; setTimeout(() => { t.disabled = false; t.classList.add('running'); const tick = () => { if (n > 4) { t.classList.remove('running'); t.innerHTML = PLAY; say('Back from the game'); return; } t.textContent = `Playing 0:0${n++}`; setTimeout(tick, 1000); }; tick(); }, 700); return; }
  if ('close' in d) { $('#modal').hidden = true; return; }
  if (d.link) return say('This opens the page in your browser');
  if (d.go) { tab = d.go; return draw(); }
  if (d.act === 'restore' || d.act === 'runs') return box(d.act === 'runs' ? 'Your last runs' : 'Restore a save', 'This is only the mockup. In the launcher your list stands here.', d.act === 'restore' ? '<button class="btn main" data-close>Back up now</button>' : '');
  if (!t.closest('#main')) return; const m = same(t); if (!m) return;
  if (t.matches('.tg')) { m.classList.toggle('on'); return later(); }
  if (t.parentElement.matches('.seg')) { m.parentElement.querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === m)); return later(); }
  if (d.act) { say('Done'); return later(); }
  later();
});
for (const kind of ['mouseover', 'focusin']) addEventListener(kind, (e) => { const m = e.target.closest?.('.mi'); if (m && !m.classList.contains('on')) document.querySelectorAll('.mi').forEach((x) => x.classList.toggle('on', x === m)); });
addEventListener('input', (e) => { if (e.target.type === 'range') { const r = e.target; r.style.setProperty('--f', 100 * (r.value - r.min) / (r.max - r.min) + '%'); r.nextElementSibling.textContent = r.value + (r.dataset.dead ? '' : '%'); } });
addEventListener('message', (e) => { if (e.data.motion) { last = e.data.motion; Motion.set(last); tell({ motion: last }); } });
