# v5.96 (your call): after a spectated game, the button reads "Watch again" and starts another spectated game (it used to start one you play).
# After a game you play, "Play again" still starts one you play.
# Usage: python3 tests/test_watch_again.py <game folder> <port>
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
ST = "JSON.stringify({ spec: !!game.spectate, over: !!game.over, t: +game.time.toFixed(1), btn: ui.ovBtn.textContent, map: game.mapName || (game.map && game.map.name) || null, ore: game.ore.length + ':' + Math.round(game.ore[0].x) })"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-map','random'); localStorage.removeItem('mini-rts-campaign')")
    pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovSpectate'); pg.wait_for_timeout(300)
    a = json.loads(pg.evaluate(ST)); pg.evaluate("for (let i=0;i<100;i++) update(0.05); endGame(true)"); pg.wait_for_timeout(200)
    e = json.loads(pg.evaluate(ST)); pg.click('#ovBtn'); pg.wait_for_timeout(300); n = json.loads(pg.evaluate(ST)); print(a, e, n, sep='\n')
    check(a['spec'], 'Spectate starts a spectated game')
    check(e['btn'] == 'Watch again', 'its results screen offers "Watch again" (%s)' % e['btn'])
    check(n['spec'] and not n['over'] and n['t'] < 2, 'which starts a new spectated game, not one you play')
    pg.evaluate("endGame(false); game.spectate=false; endGame(false)"); pg.wait_for_timeout(200)
    e2 = json.loads(pg.evaluate(ST)); pg.click('#ovBtn'); pg.wait_for_timeout(300); n2 = json.loads(pg.evaluate(ST))
    check(e2['btn'] == 'Play again' and not n2['spec'], 'after a game you play, "Play again" starts one you play (%s, spectating %s)' % (e2['btn'], n2['spec']))
    check(not errs, 'no page errors %s' % errs[:2])
    b.close()
print('PASS' if ok else 'FAIL')
