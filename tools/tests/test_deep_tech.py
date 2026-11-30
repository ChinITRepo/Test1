# v5.88 (your call): the computer puts its Tech Centre, Nuclear Reactor and Satellite Radar deep in its base: far from its ways in
# and from the enemy. Measured on Hard (Large and Huge), each faction, 12 minutes: each one as it's placed: each of them against the computer's other buildings.
# Usage: python3 tests/test_deep_tech.py <game folder> <port> [report-only]
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
ok = True
def check(cond, msg):
    global ok
    print(('  ok   ' if cond else '  FAIL ') + msg); ok = ok and cond
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    placed = []
    for mp, fac in [('large', 'legion'), ('large', 'ashen'), ('huge', 'legion'), ('huge', 'ashen')]:
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-faction','{fac}'); localStorage.setItem('mini-rts-map','{mp}'); localStorage.setItem('mini-rts-difficulty','hard')")
        pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
        r = json.loads(pg.evaluate("""(()=>{ const log = []; const origDeep = aiPlaceDeep, origPlace = placeBuilding;
          let viaDeep = false;
          aiPlaceDeep = t => { viaDeep = true; try { return origDeep(t); } finally { viaDeep = false; } };
          placeBuilding = (team, type, x, y, v) => { const ok = origPlace(team, type, x, y, v);
            if (ok && team === 1 && ['tech', 'reactor', 'satellite'].includes(type)) { const hq = hqOf(1), ents = findEntrances(1);
              const ed = (bx, by) => Math.min(...ents.map(c => Math.hypot(c.x - bx, c.y - by)));
              const others = game.ents.filter(b => b.team === 1 && isBuilding(b) && !isWallType(b.type) && !isTurretType(b.type) && b.type !== 'sam' && !b.ruin && !['tech', 'reactor', 'satellite'].includes(b.type) && Math.hypot(b.x - hq.x, b.y - hq.y) < 900).map(b => ed(b.x, b.y));
              log.push({ type, t: Math.round(game.time), ent: Math.round(ed(x, y)), deep: viaDeep, beat: Math.round(100 * others.filter(o => o <= ed(x, y)).length / Math.max(1, others.length)) }); }
            return ok; };
          for (let i = 0; i < 20 * 60 * 12; i++) update(0.05);
          aiPlaceDeep = origDeep; placeBuilding = origPlace;
          return JSON.stringify(log); })()"""))
        print(mp, fac, r)
        if len(sys.argv) < 4:
            placed.extend(r)
            for d in r:
                check(d['beat'] >= 60, '%s %s: its %s (%ss) went %d from the nearest way in, further than %d%% of its other buildings%s' % (mp, fac, d['type'], d['t'], d['ent'], d['beat'], '' if d['deep'] else ' (no deep spot fitted)'))
        check(not errs, 'no page errors %s' % errs[:2]); pg.close()
    if len(sys.argv) < 4: check(len(placed) >= 4, '%d placed in all (how soon the computer gets there varies a lot)' % len(placed))
    b.close()
print('PASS' if ok else 'FAIL')
