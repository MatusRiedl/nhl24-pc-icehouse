// Presses, slides and page changes. The launcher draws its page anew after each click, so what moves is remembered here
// and goes on in the new page from the same moment. Follows Windows' "Animation effects" setting.
(() => {
  const root = document.documentElement, $$ = (s, r = document) => [...r.querySelectorAll(s)], now = () => performance.now();
  const less = matchMedia('(prefers-reduced-motion: reduce)');
  const on = () => !less.matches;
  const apply = () => { root.classList.toggle('motion', on()); };
  less.addEventListener('change', apply); apply();
  const run = (el, frames, ms, easing = 'ease-out', more = {}) => { const { at = 0, ...o } = more, a = el.animate(frames, { duration: ms, easing, ...o }); if (at) a.currentTime = at; return a; };
  const SOFT = 'cubic-bezier(.2, .8, .2, 1)';

  // ---- press: quick down, soft back up
  const ROW = '.mi, .key, .team, .rteam, tr.pk, .ln-row, .tbl-row, .item', HIT = `button, ${ROW}, .picker > div`;
  const PRESS = 70, BACK = 260;
  let down = null, back = null;
  const name = (el) => { const d = JSON.stringify({ ...el.dataset }); return el.id || (d !== '{}' ? d : [...el.classList].filter((c) => !/^(on|sel|mo-)/.test(c)).join(' ')); };
  const place = (el) => { const n = name(el); return [n, $$(HIT).filter((x) => name(x) === n).indexOf(el)]; };
  const find = (p) => p.el.isConnected ? p.el : $$(HIT).filter((x) => name(x) === p.at[0])[p.at[1]];
  const depth = (el) => el.matches(ROW) ? 0 : el.matches('.link') ? .97 : el.offsetWidth > 260 ? .985 : el.offsetWidth > 130 ? .965 : .94;
  const low = (el) => { const d = depth(el); return d ? { transform: `scale(${d})`, filter: 'brightness(.88)' } : { transform: 'translateX(3px)', filter: 'brightness(.9)' }; };
  const high = (el) => { const d = depth(el); return d ? { transform: `scale(${1 + (1 - d) * .35})`, filter: 'none', offset: .45 } : { transform: 'translateX(-.5px)', filter: 'none', offset: .45 }; };
  const REST = { transform: 'none', filter: 'none' };
  function light(el, x, y) {
    const r = el.getBoundingClientRect(), box = document.createElement('div'), dot = document.createElement('i'), far = Math.min(Math.hypot(r.width, r.height), 420);
    box.className = 'mo-tap'; box.style.cssText = `left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px;border-radius:${getComputedStyle(el).borderRadius}`;
    dot.style.left = (x ?? r.left + r.width / 2) - r.left + 'px'; dot.style.top = (y ?? r.top + r.height / 2) - r.top + 'px';
    box.append(dot); document.body.append(box);
    run(dot, [{ transform: 'scale(4)', opacity: 1 }, { transform: `scale(${far * .75})`, opacity: .7, offset: .6 }, { transform: `scale(${far})`, opacity: 0 }], 420, 'cubic-bezier(.2, .6, .3, 1)').finished.catch(() => {}).then(() => box.remove());
  }
  function press(el, x, y) {
    if (!on() || down || el.disabled || el.matches('.off')) return;
    down = { el, at: place(el), t: now() }; el.classList.add('mo-down');
    down.a = run(el, [REST, low(el)], PRESS, 'ease-out', { fill: 'forwards' });
    if (!el.matches('.link')) light(el, x, y);
  }
  function release() {
    if (!down) return;
    const d = down; down = null;
    setTimeout(() => { back = { el: d.el, at: d.at, t: now() }; lift(); }, Math.max(0, PRESS - (now() - d.t)));
    const lift = () => { d.a.cancel(); d.el.classList.remove('mo-down'); const el = find(back); if (el) rise(el, 0); };
  }
  const rise = (el, at) => run(el, [low(el), high(el), REST], BACK, 'ease-out', { at });
  addEventListener('pointerdown', (e) => { const el = e.button === 0 && e.target.closest?.(HIT); if (el) press(el, e.clientX, e.clientY); }, true);
  for (const k of ['pointerup', 'pointercancel', 'blur']) addEventListener(k, release, true);
  addEventListener('keydown', (e) => { if ((e.key === 'Enter' || e.key === ' ') && !e.repeat) { const el = document.activeElement?.closest?.(HIT); if (el) press(el); } }, true);
  addEventListener('keyup', release, true);

  // ---- after a click: app.js changes the page in place, or draws another tab
  const main = document.querySelector('#main');
  const shown = {}, knobs = {}, slides = {}, moving = new WeakMap(); let page = null, boxOpen = false;
  const SLIDE = 240;
  const rect = (el) => ({ x: el.offsetLeft, y: el.offsetTop, w: el.offsetWidth, h: el.offsetHeight });
  const css = (r) => ({ transform: `translate(${r.x}px, ${r.y}px)`, width: r.w + 'px', height: r.h + 'px' });
  const still = (el) => { el.style.transition = 'none'; getComputedStyle(el).backgroundColor; el.style.transition = ''; };   // its colour changes at once
  function slide(group, key) {
    const list = $$(group.matches('.menu') ? '.mi' : 'button', group), i = list.findIndex((x) => x.classList.contains('on')), el = list[i], was = shown[key];
    if (!el) { delete shown[key]; return; }
    if (was && was.i !== i && list[was.i]) still(list[was.i]);
    const r = rect(el), moved = was && was.i !== i && list[was.i];
    if (moved) { const ghost = group.querySelector('.mo-thumb'); slides[key] = { from: ghost ? { x: new DOMMatrix(getComputedStyle(ghost).transform).e, y: new DOMMatrix(getComputedStyle(ghost).transform).f, w: ghost.offsetWidth, h: ghost.offsetHeight } : was.r, i: was.i, t: now() }; }
    shown[key] = { i, r };
    const s = slides[key], at = s ? now() - s.t : Infinity;
    if (at >= SLIDE || (!moved && group.querySelector('.mo-thumb'))) return;
    group.querySelectorAll('.mo-thumb').forEach((x) => x.remove()); list.forEach((x) => x.classList.remove('mo-sliding'));
    const look = getComputedStyle(el), t = document.createElement('span'); t.className = 'mo-thumb'; t.style.background = look.backgroundColor; t.style.borderRadius = look.borderRadius;
    const ink = look.color, old = list[s.i]; el.classList.add('mo-sliding'); group.append(t);
    run(t, [css(s.from), css(r)], SLIDE, SOFT, { at, fill: 'forwards' }).finished.then(() => { if (!t.isConnected) return; t.remove(); el.classList.remove('mo-sliding'); }, () => {});
    run(el, [{ color: '#fff' }, { color: '#fff', offset: .45 }, { color: ink }], SLIDE * .6, 'linear', { at: Math.min(at, SLIDE * .6) });   // dark once the block is under it
    if (old) run(old, [{ color: ink }, { color: getComputedStyle(old).color }], SLIDE * .45, 'ease-out', { at: Math.min(at, SLIDE * .45) });
  }
  function knob(el, key) {
    const v = el.classList.contains('on'), was = knobs[key]; if (!was || was.v !== v) knobs[key] = { v, t: was ? now() : -1e9 };
    const at = now() - knobs[key].t; if (at >= 260 || moving.get(el)?.v === v) return;
    moving.get(el)?.all.forEach((x) => x.cancel()); const all = [], mine = { v, all }; moving.set(el, mine); const a = 'translateX(0)', b = 'translateX(22px)', from = v ? a : b, to = v ? b : a;
    all.push(run(el, [{ transform: from }, { transform: v ? 'translateX(24px)' : 'translateX(-2px)', offset: .6 }, { transform: to }], 260, 'ease-out', { at, pseudoElement: '::after' }));
    all.push(run(el, [{ backgroundColor: v ? '#1C2030' : '#1F9E5C' }, { backgroundColor: v ? '#1F9E5C' : '#1C2030' }], 200, 'ease-out', { at: Math.min(at, 200) }));
    all[0].finished.then(() => { if (moving.get(el) === mine) moving.delete(el); }, () => {});
  }
  function turn(to) {
    const order = $$('.tab').map((x) => x.dataset.go), dir = Math.sign(order.indexOf(to) - order.indexOf(page)) || 1; const first = page === null; page = to; if (first) return;
    for (const o of [shown, knobs, slides]) for (const k in o) if (k !== 'tabs') delete o[k];             // what changed on another tab is just there
    const parts = $$('#main .page > *'), frame = document.querySelector('#tools'), tools = frame && getComputedStyle(frame).display !== 'none';
    (tools ? [...(document.querySelector('.work').classList.contains('split') ? parts.slice(0, 1) : []), frame] : parts).forEach((el, i) =>
      run(el, [{ opacity: .8, transform: `translateX(${dir * 22}px)` }, REST2], 280, SOFT, { delay: i * 30, fill: 'backwards' }));                       // from .8, not from nothing: an empty page in between is a blink
  }
  const REST2 = { opacity: 1, transform: 'none' };
  function look() {
    if (!on()) return;
    const p = main.dataset.tab; if (p !== page) turn(p);
    $$('.tabs, #main .seg, #main .menu').forEach((g, i) => slide(g, g.matches('.tabs') ? 'tabs' : p + (g.firstElementChild?.dataset.set || i)));
    $$('#main .tg').forEach((t, i) => knob(t, p + name(t)));
    const m = document.querySelector('#modal'), open = m && !m.hidden;
    if (open && !boxOpen) { run(m, [{ opacity: 0 }, { opacity: 1 }], 160); if (m.firstElementChild) run(m.firstElementChild, [{ opacity: 0, transform: 'translateY(14px) scale(.97)' }, { opacity: 1, transform: 'none' }], 260, 'cubic-bezier(.2, 1.2, .3, 1)'); }
    boxOpen = open;
    if (back && now() - back.t < BACK && !back.el.isConnected) { const el = find(back); if (el) { rise(el, now() - back.t); back.el = el; } }
    if (down && !down.el.isConnected) { const el = find(down); if (el) { down.el = el; el.classList.add('mo-down'); down.a = run(el, [low(el), low(el)], 1, 'linear', { fill: 'forwards' }); } }
  }
  if (main) new MutationObserver(look).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class', 'hidden', 'data-tab'] });
  new MutationObserver((l) => { if (on()) for (const m of l) for (const n of m.addedNodes) if (n.classList?.contains('picker')) run(n, [{ opacity: 0, transform: 'translateY(-6px) scaleY(.96)' }, { opacity: 1, transform: 'none' }], 150, SOFT); }).observe(document.body, { childList: true });

  // ---- background: the drawing split into layers that drift apart a little
  const deco = document.querySelector('#deco'), ground = document.querySelector('.ground');
  if (deco) {
    const kids = [...deco.children].filter((x) => x.tagName !== 'defs'), kind = (x) => { const w = +x.getAttribute('width'), d = x.getAttribute('d') || ''; return x.tagName === 'rect' ? (w && x.getAttribute('fill').startsWith('url') ? 0 : +x.getAttribute('height') > 9 ? 1 : 2) : d.includes('h8') || d.includes('l9') ? 3 : -1; };
    for (const n of [0, 1, 2, 3]) { const s = deco.cloneNode(false); s.id = ''; s.setAttribute('class', 'lay l' + n); s.append(...kids.filter((x) => kind(x) === n)); ground.append(s); }
    for (const c of ['a', 'b']) ground.append(Object.assign(document.createElement('div'), { className: 'glow ' + c }));
    const g = document.createElement('div'); g.className = 'glint'; g.append(document.createElement('i')); ground.append(g);
    // moved on 30 times a second, not at the screen's 144 or more, and only while the launcher is in front and no game runs
    let last = now();
    setInterval(() => {
      const t = now(), by = Math.min(t - last, 100); last = t;
      if (on() && document.hasFocus() && !document.querySelector('.play.running')) for (const a of ground.getAnimations({ subtree: true })) a.currentTime += by;
    }, 33);
  }
  if (main) look();
})();
