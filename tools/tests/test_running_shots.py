# v5.83: shooting on the run (your call): units under a plain move order fire at enemy units in range as they pass, without
# stopping or turning to chase, on both sides; artillery doesn't (it has to stop); buildings aren't shot at on the move.
# Usage: python3 tests/test_running_shots.py <game folder> <port>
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
PASS = """((a, b, gap)=>{ game.ents = game.ents.filter(e => !isUnit(e) || e.type === 'settler'); game.aiOff = true;
  // an open stretch of grass in the middle of the map's top half
  let y0 = null, x0 = null;
  for (let y = 300; y < H / 2 && y0 === null; y += 25) for (let x = W / 2 - 500; x < W / 2 + 200; x += 25) {
    let clear = true; for (let dx = -40; dx <= 560 && clear; dx += 20) for (const dy of [0, gap]) if (terrainAt(x + dx, y + dy) !== T.GRASS) clear = false;
    if (clear && !game.ents.some(b => isBuilding(b) && Math.abs(b.x - x - 260) < 500 && Math.abs(b.y - y) < 300)) { x0 = x; y0 = y; break; }
  }
  if (y0 === null) return JSON.stringify({ noRoom: true });
  const A = spawn(a, 0, x0, y0), B = spawn(b, 1, x0 + 520, y0 + gap);
  for (const u of [A, B]) { u.hp = u.maxHp = u.maxHp * 20; }   // (tough enough to get past each other)
  A.order = { type: 'move', x: x0 + 520, y: y0 }; B.order = { type: 'move', x: x0, y: y0 + gap };
  const hp0 = [A.hp, B.hp]; let turned = false, stoppedA = 0, stoppedB = 0, lx = [A.x, B.x];
  for (let i = 0; i < 20 * 25; i++) { update(0.05);
    if (A.order && A.order.type !== 'move' || B.order && B.order.type !== 'move') turned = true;
    if (A.order && Math.abs(A.x - lx[0]) < 0.01) stoppedA++; if (B.order && Math.abs(B.x - lx[1]) < 0.01) stoppedB++; lx = [A.x, B.x];
    if (!A.order && !B.order) break; }
  return JSON.stringify({ hitA: Math.round(hp0[0] - A.hp), hitB: Math.round(hp0[1] - B.hp), arrivedA: !A.order, arrivedB: !B.order, turned, stoppedA, stoppedB }); })"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-faction','all'); localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','easy')")
    def run(a, bb, gap=60):
        pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
        pg.evaluate("runAI = () => {}")
        return json.loads(pg.evaluate(PASS + f"('{a}','{bb}',{gap})"))
    for a, bb in [('soldier', 'soldier'), ('light', 'buggy'), ('rocket', 'light'), ('bike', 'soldier')]:
        r = run(a, bb); print(a, 'vs', bb, r)
        check(not r.get('noRoom') and r['hitA'] > 0 and r['hitB'] > 0, '%s and %s running past each other both get shot: %s / %s damage' % (a, bb, r.get('hitA'), r.get('hitB')))
        check(r.get('arrivedA') and r.get('arrivedB') and not r.get('turned'), 'and both keep running to where they were sent (no stopping to fight)')
    r = run('artillery', 'soldier', 120); print('artillery', r)
    check(r.get('hitB', 1) == 0, "artillery on the move doesn't fire (it has to stop): the Soldier took %s" % r.get('hitB'))
    check(not errs, 'no page errors %s' % errs[:3])
    b.close()
print('PASS' if ok else 'FAIL')
