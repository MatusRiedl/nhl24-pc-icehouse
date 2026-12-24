"""Puts the motion mockup into one page: the launcher's own style files, a picture of each tab, and motion.css + motion.js.
usage: python build.py <pages.json> <out.html>    (pages.json: the HTML of each tab, taken from a running launcher)"""
import base64, json, pathlib, re, sys
here = pathlib.Path(__file__).parent; web = here.parents[1] / 'icehouse' / 'web'
o = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
def b64(p): return base64.b64encode(p.read_bytes()).decode()
def css(*names):
    out = []
    for n in names:
        p = web / n
        out.append(re.sub(r"url\((?!\"|')([^)]+\.woff2)\)", lambda m: f"url(data:font/woff2;base64,{b64((p.parent / m[1]).resolve())})", p.read_text(encoding='utf-8')))
    return '\n'.join(out)
def clean(h):
    h = re.sub(r'[A-Z]:\\(?:[^\\<>\"]+\\)*NHL24-PC-ICEHOUSE\\(run|engine-build\\copy)\\', lambda m: 'D:\\Games\\NHL 24' + ('' if m[1] != 'run' else ' (2)') + '\\', h)
    h = h.replace('NHL 24 (engine-build)', 'NHL 24')
    return re.sub(r'src="(icons/[^"]+\.png)"', lambda m: f'src="data:image/png;base64,{b64(web / m[1])}"', h)
mcss, mjs = (here / 'motion.css').read_text(encoding='utf-8'), (here / 'motion.js').read_text(encoding='utf-8')
if len(sys.argv) > 3: mcss, mjs = '', 'window.Motion = { set() {} };'   # today's look, to compare
P = {k: clean(v) for k, v in o['pages'].items()}; T = {k: P.pop(k) for k in ('roster', 'lines', 'ratings')}; T['updates'] = clean(o['updTools'])
j = lambda x: json.dumps(x, ensure_ascii=False).replace('</', '<\\/')
picker = (web / 'picker.js').read_text(encoding='utf-8')
end = '</' + 'script>'
tools = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><style>{css('tools/css/tokens.css', 'tools/css/app.css', 'tools/css/roster.css', 'tools/css/lines.css', 'tools/css/launcher.css', 'tools/css/look.css', 'picker.css')}\n{mcss}</style></head><body><script>{picker}{end}<script>{mjs}{end}<script>
const T = {j(T)}; addEventListener('message', (e) => {{ const d = e.data; if (d.motion) Motion.set(d.motion); if (d.page && T[d.page]) {{ document.querySelectorAll('body > :not(script)').forEach((x) => x.remove()); document.body.insertAdjacentHTML('afterbegin', T[d.page]); }} }});
addEventListener('click', (e) => {{ const t = e.target.closest('button, .rteam, .tbl-row, .item'); if (!t) return;
  if (t.matches('.rteam, .tbl-row, .item')) {{ t.parentElement.querySelectorAll(':scope > .sel').forEach((x) => x.classList.remove('sel')); t.classList.add('sel'); }}
  else if (t.matches('.toggle')) t.classList.toggle('on');
  else if (t.matches('.ln-slot')) {{ document.querySelectorAll('.ln-slot.on').forEach((x) => x.classList.remove('on')); t.classList.add('on'); }}
  else if (t.parentElement.matches('.seg')) {{ const g = t.parentElement, th = g.querySelector('.thumb'); g.querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === t)); if (th) {{ th.style.width = t.offsetWidth + 'px'; th.style.transform = `translateX(${{t.offsetLeft}}px)`; }} }} }});
{end}</body></html>'''
shell = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><style>{css('look.css', 'picker.css')}\n{mcss}</style></head><body>{clean(o['ground'])}{o['head'] and clean(o['head'])}<div class="work"><iframe id="tools" title="ICEHOUSE roster tools"></iframe><main id="main" data-tab="play">{P['play']}</main></div>{o['foot']}<div class="modal" id="modal" hidden></div>
<script>{picker}{end}<script>{(here / 'fake.js').read_text(encoding='utf-8').replace('"@PAGES@"', j(P)).replace('"@TOOLS@"', j(tools))}{end}<script>{mjs}{end}</body></html>'''
out = (here / 'frame.html').read_text(encoding='utf-8').replace('"@SHELL@"', j(shell).replace('<!--', '<\\!--'))
pathlib.Path(sys.argv[2]).write_text(out, encoding='utf-8'); print(len(out) // 1024, 'KB', re.findall(r'NHL24-PC-ICEHOUSE|engine-build|C:\\\\Users', out)[:3])
