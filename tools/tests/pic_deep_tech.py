# v5.88: the computer's Tech Centre, Nuclear Reactor and Satellite Radar go deep in its base. Lets the computer build for N minutes
# (your side does nothing and can't lose), then pictures its base with everything in view: its deep buildings ringed in gold,
# its ways in marked in red.
# Usage: python3 tests/pic_deep_tech.py <game folder> <port> <map> <minutes> <out.png> [your faction]
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
m, mins, out = sys.argv[3], float(sys.argv[4]), sys.argv[5]; fac = sys.argv[6] if len(sys.argv) > 6 else 'legion'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 1000, 'height': 700}, device_scale_factor=2)
    pg.goto(f'http://127.0.0.1:{sys.argv[2]}/index.html')
    pg.evaluate(f"localStorage.setItem('mini-rts-map','{m}'); localStorage.setItem('mini-rts-faction','{fac}'); localStorage.setItem('mini-rts-difficulty','hard'); localStorage.removeItem('mini-rts-sandbox')")
    pg.goto(f'http://127.0.0.1:{sys.argv[2]}/index.html'); pg.wait_for_timeout(1500); pg.click('#menuSkirmish'); pg.click('#ovBtn')
    r = json.loads(pg.evaluate(f"""(()=>{{ for (const t of [0, 1]) deploy(game.ents.find(e => e.team === t && e.type === 'settler')); const h0 = hqOf(0); h0.hp = h0.maxHp = 1e9;
      for (let i = 0; i < 20 * 60 * {mins}; i++) {{ update(0.05); if (game.over) break; }}
      const hq = hqOf(1), ents = findEntrances(1);
      const deep = game.ents.filter(e => e.team === 1 && ['tech', 'reactor', 'satellite'].includes(e.type));
      const pts = [hq, ...deep, ...ents]; const xs = pts.map(q => q.x), ys = pts.map(q => q.y);
      window.__view = {{ x: (Math.min(...xs) + Math.max(...xs)) / 2, y: (Math.min(...ys) + Math.max(...ys)) / 2, w: Math.max(...xs) - Math.min(...xs) + 400, h: Math.max(...ys) - Math.min(...ys) + 400 }};
      window.__marks = [...deep.map(d => ({{ x: d.x, y: d.y, r: d.size * 0.8, kind: 'deep', label: NAMES[d.type] }})), ...ents.map(c => ({{ x: c.x, y: c.y, r: 40, kind: 'ent', label: 'way in' }}))];
      return JSON.stringify({{ t: Math.round(game.time), deep: deep.map(d => d.type + '@' + Math.round(Math.min(...ents.map(c => Math.hypot(c.x - d.x, c.y - d.y))))), ents: ents.length }}); }})()"""))
    print(json.dumps(r))
    pg.evaluate("""(()=>{ for (const f of fog) { f.exp.fill(1); f.vis.fill(1); } const v = __view; cam.x = v.x; cam.y = v.y;
      setZoom(Math.min(scr.w / v.w, scr.h / v.h) / (scale() / cam.zoom)); clampCam();
      for (let i = 0; i < 2; i++) { for (const f of fog) { f.exp.fill(1); f.vis.fill(1); } update(0.05); } game.paused = true; })()""")
    pg.wait_for_timeout(600)
    pg.evaluate("""(()=>{ document.querySelectorAll('.ovl, #pauseMenu, .overlay').forEach(e => { if (e.id !== 'game') e.style.display = 'none'; });
      const s = scale(), cv = document.querySelector('canvas').getBoundingClientRect();
      for (const k of __marks) { const sx = cv.left + (k.x - cam.x) * s + scr.w / 2, sy = cv.top + (k.y - cam.y) * s + scr.h / 2, r = k.r * s;
        const c = document.createElement('div'); const col = k.kind === 'deep' ? '#ffd23f' : '#ff4a4a';
        c.style.cssText = `position:fixed;left:${sx - r}px;top:${sy - r}px;width:${2 * r}px;height:${2 * r}px;border:3px ${k.kind === 'deep' ? 'solid' : 'dashed'} ${col};border-radius:50%;z-index:9999;pointer-events:none`;
        const t = document.createElement('div'); t.textContent = k.label;
        t.style.cssText = `position:fixed;left:${sx - 80}px;top:${sy + r + 2}px;width:160px;text-align:center;color:${col};font:bold 14px sans-serif;text-shadow:0 0 3px #000,0 0 3px #000;z-index:9999;pointer-events:none`;
        document.body.append(c, t); } })()""")
    pg.wait_for_timeout(200); pg.screenshot(path=out)
    b.close()
