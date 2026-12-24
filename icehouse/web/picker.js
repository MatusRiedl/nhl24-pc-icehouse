// The lists of every <select>, drawn in the page. WebView2 opens its own list as a separate window, which can stay
// invisible (seen on Windows 11). The select stays the control: a pick sets its value and sends its change event.
(() => {
  let sel = null, menu = null, at = -1, typed = '', typedAt = 0;
  const rows = () => [...menu.children];
  function close() { menu?.remove(); menu = sel = null; }
  function mark(i, show = true) {
    if (!sel.options[i]) return;
    at = i; rows().forEach((r, k) => r.classList.toggle('at', k === i));
    if (show) rows()[i].scrollIntoView({ block: 'nearest' });
  }
  function step(by) { let i = at; do i += by; while (sel.options[i]?.disabled); mark(i); }
  function pick(i) {
    const s = sel, o = s.options[i];
    if (!o || o.disabled) return;
    const changed = s.selectedIndex !== i;
    close();
    if (changed) { s.selectedIndex = i; s.dispatchEvent(new Event('change', { bubbles: true })); }
  }
  function open(s) {
    close(); sel = s; s.focus();
    menu = document.createElement('div'); menu.className = 'picker'; menu.setAttribute('role', 'listbox');
    for (const o of s.options) {
      const r = document.createElement('div');
      r.textContent = o.label; r.setAttribute('role', 'option'); r.setAttribute('aria-selected', o.selected);
      if (o.disabled) r.className = 'off';
      menu.append(r);
    }
    document.body.append(menu);
    const b = s.getBoundingClientRect(), below = innerHeight - b.bottom - 10, above = b.top - 10;
    const up = below < Math.min(menu.scrollHeight, 220) && above > below;
    menu.style.minWidth = b.width + 'px'; menu.style.maxHeight = Math.min(up ? above : below, 380) + 'px';
    menu.style.left = Math.max(6, Math.min(b.left, innerWidth - menu.offsetWidth - 6)) + 'px';
    menu.style.top = (up ? b.top - menu.offsetHeight - 3 : b.bottom + 3) + 'px';
    mark(s.selectedIndex);
  }
  const usable = (e) => e.target instanceof HTMLSelectElement && !e.target.disabled ? e.target : null;
  addEventListener('mousedown', (e) => {
    if (menu?.contains(e.target)) { e.preventDefault(); return; }
    const s = usable(e), same = s && s === sel;
    if (menu) close();
    if (s && e.button === 0) { e.preventDefault(); if (!same) open(s); }
  }, true);
  addEventListener('click', (e) => {
    if (!menu?.contains(e.target)) return;
    e.stopPropagation();
    const i = rows().indexOf(e.target); if (i >= 0) pick(i);
  }, true);
  addEventListener('mousemove', (e) => { const i = menu ? rows().indexOf(e.target) : -1; if (i >= 0 && i !== at) mark(i, false); }, true);
  addEventListener('keydown', (e) => {
    const k = e.key;
    if (!menu) { const s = usable(e); if (s && [' ', 'Enter', 'ArrowDown', 'ArrowUp', 'F4'].includes(k)) { e.preventDefault(); e.stopPropagation(); open(s); } return; }
    if (k === 'Tab') return close();
    e.preventDefault(); e.stopPropagation();
    if (k === 'Escape' || k === 'F4') close();
    else if (k === 'Enter' || (k === ' ' && Date.now() - typedAt > 800)) pick(at);
    else if (k === 'ArrowDown') step(1);
    else if (k === 'ArrowUp') step(-1);
    else if (k === 'Home') { at = -1; step(1); }
    else if (k === 'End') { at = sel.options.length; step(-1); }
    else if (k.length === 1 && !e.ctrlKey && !e.altKey) {
      typed = (Date.now() - typedAt > 800 ? '' : typed) + k.toLowerCase(); typedAt = Date.now();
      const i = [...sel.options].findIndex((o) => !o.disabled && o.label.toLowerCase().startsWith(typed)); if (i >= 0) mark(i);
    }
  }, true);
  addEventListener('blur', () => { if (menu) close(); });
  addEventListener('resize', () => { if (menu) close(); });
  addEventListener('scroll', (e) => { if (menu && e.target !== menu) close(); }, true);
  new MutationObserver(() => { if (menu && (!sel.isConnected || sel.disabled)) close(); }).observe(document, { childList: true, subtree: true, attributes: true, attributeFilter: ['disabled'] });
})();
