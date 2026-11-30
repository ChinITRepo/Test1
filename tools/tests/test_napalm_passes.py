# v5.84: the Napalm Strike (your call): the plane makes 3 passes, each across the target at another angle, 3 s apart, and every
# pass sets the trees under it alight (spreading as forest fires do). Checks: 3 strips, timed 3 s apart, infantry on each
# strip burned, enemy infantry in the trees killed by the fire, forest under the strips burns out to open ground; with a
# picture folder, saves the strike mid-way.
# Usage: python3 tests/test_napalm_passes.py <game folder> <port> [picture folder]
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
pics = sys.argv[3] if len(sys.argv) > 3 else None
ok = True
def check(cond, msg):
    global ok
    print(('  ok   ' if cond else '  FAIL ') + msg); ok = ok and cond
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 900, 'height': 600}, device_scale_factor=2 if pics else 1); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-faction','ashen'); localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','easy')")
    pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    r = json.loads(pg.evaluate("""(()=>{ runAI = () => {}; for (const t of [0, 1]) { const st = game.ents.find(e => e.team === t && e.type === 'settler'); if (st) deploy(st); } for (let i = 0; i < 100; i++) update(0.05);
      const h = hqOf(0), sat = spawn('satellite', 0, h.x + 160, h.y + 60); sat.built = true; sat.progress = 1;
      fog[0].vis.fill(1); fog[0].exp.fill(1); const realFog = updateFog; updateFog = () => {};
      // a spot at the edge of a big forest on the far half: open grass to one side, trees to the other
      let tgt = null;
      for (let y = 200; y < H - 300 && !tgt; y += 25) for (let x = W / 2 + 100; x < W - 200; x += 25) {
        let f = 0, g = 0; for (let a = 0; a < 6.28; a += 0.4) for (const rr of [60, 120]) { const t = terrainAt(x + Math.cos(a) * rr, y + Math.sin(a) * rr); if (t === T.FOREST) f++; else if (t === T.GRASS) g++; }
        if (f >= 12 && g >= 12 && !game.ents.some(e => isBuilding(e) && Math.hypot(e.x - x, e.y - y) < 260)) { tgt = { x, y }; break; }
      }
      const lines = napalmLines(0, tgt.x, tgt.y);
      // a Soldier of theirs on each strip, 100 from the middle (out on its own arm), plus one hidden in the trees nearby
      const vic = lines.map(l => { const s = spawn('soldier', 1, tgt.x + l.dx * 100, tgt.y + l.dy * 100); s.passive = true; return s; });
      let treeSpot = null; for (let a = 0; a < 6.28 && !treeSpot; a += 0.2) { const x = tgt.x + Math.cos(a) * 90, y = tgt.y + Math.sin(a) * 90; if (terrainAt(x, y) === T.FOREST && !lines.some(l => segDist(x, y, l.x1, l.y1, l.x2, l.y2) < NAPALM_HALF + 20)) treeSpot = { x, y }; }
      const hid = treeSpot ? spawn('soldier', 1, treeSpot.x, treeSpot.y) : null; if (hid) hid.passive = true;
      for (const v of vic.concat(hid ? [hid] : [])) { v.order = null; v.cooldown = 1e9; }
      const forestBefore = (() => { let n = 0; for (let r = 0; r < TROWS; r++) for (let c = 0; c < TCOLS; c++) if (terrain[r * TCOLS + c] === T.FOREST && Math.hypot(c * TC + TC / 2 - tgt.x, r * TC + TC / 2 - tgt.y) < 200) n++; return n; })();
      const okCall = callNapalm(0, tgt.x, tgt.y);
      const hitAt = vic.map(() => null), out = { okCall, passes: game.strikes.length, hitAt, fires: 0 };
      for (let i = 0; i < 20 * 20; i++) { for (const v of vic.concat(hid ? [hid] : [])) { v.order = null; v.cooldown = 1e9; }
        update(0.05);
        vic.forEach((v, k) => { if (hitAt[k] === null && v.hp < v.maxHp) hitAt[k] = +game.time.toFixed(1); });
        out.fires = Math.max(out.fires, Object.keys(game.fires).length);
        if (i === 20 * 6) window.__snap = true; if (window.__snap && i === 20 * 6) break; }
      window.__T = { tgt, vic: vic.map(v => v.id), hid: hid && hid.id, forestBefore, hitAt, lines };
      return JSON.stringify({ ...out, tgt, treeSpot: !!treeSpot, forestBefore }); })()"""))
    if pics:
        pg.evaluate("(()=>{ game.spectate = true; cam.x = __T.tgt.x; cam.y = __T.tgt.y; setZoom(1.3); clampCam(); })()"); pg.wait_for_timeout(500); pg.screenshot(path=f"{pics}/napalm_passes.png"); pg.evaluate("game.spectate = false")
    r2 = json.loads(pg.evaluate("""(()=>{ const T = window.__T; const t0 = game.time;
      for (let i = 0; i < 20 * 25; i++) { for (const id of T.vic.concat(T.hid ? [T.hid] : [])) { const v = byId(id); if (v) { v.order = null; v.cooldown = 1e9; } }
        update(0.05); T.vic.forEach((id, k) => { const v = byId(id); if (T.hitAt[k] === null && v && v.hp < v.maxHp) T.hitAt[k] = +game.time.toFixed(1); }); }
      let forestAfter = 0; for (let r = 0; r < TROWS; r++) for (let c = 0; c < TCOLS; c++) if (terrain[r * TCOLS + c] === T.FOREST && Math.hypot(c * TC + TC / 2 - T.tgt.x, r * TC + TC / 2 - T.tgt.y) < 200) forestAfter++;
      const alive = T.vic.map(id => !!byId(id) && byId(id).hp > 0), hidAlive = T.hid ? !!byId(T.hid) && byId(T.hid).hp > 0 : null;
      return JSON.stringify({ hitAt: T.hitAt, alive, hidAlive, forestBefore: T.forestBefore, forestAfter }); })()"""))
    print(r); print(r2)
    check(r['okCall'] and r['passes'] == 3, 'one call puts 3 passes in the air (%s strikes)' % r['passes'])
    h = r2['hitAt']
    check(all(x is not None for x in h), 'a Soldier on each of the 3 strips gets burned: at %s s' % h)
    if all(x is not None for x in h):
        gaps = [round(h[1] - h[0], 1), round(h[2] - h[1], 1)]
        check(all(2.5 <= g <= 3.5 for g in gaps), 'the passes come about 3 s apart (%s)' % gaps)
    check(not any(r2['alive']), 'all 3 die (%s still alive)' % r2['alive'])
    check(r['fires'] > 5, 'the trees under the strips catch fire (%d burning at once)' % r['fires'])
    check(r2['forestAfter'] < r2['forestBefore'], 'forest near the target burns out to open ground: %d of %d forest tiles left within 200' % (r2['forestAfter'], r2['forestBefore']))
    if r2['hidAlive'] is not None: check(r2['hidAlive'] is False, 'a Soldier hiding in the trees beside the strips is caught by the spreading fire')
    else: print('  (no forest spot clear of the strips here to hide a Soldier in: the fire took all the nearby trees)')
    check(not errs, 'no page errors %s' % errs[:3])
    b.close()
print('PASS' if ok else 'FAIL')
