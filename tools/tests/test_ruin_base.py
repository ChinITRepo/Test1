# v5.88 (your call): once the Ashen computer has its jungle Barracks, it goes straight on to take the rest of that ruined base
# (Power Plant and Radar on Large and Huge, Radar on Classic) and its Engineers repair them too.
# Usage: python3 tests/test_ruin_base.py <game folder> <port>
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
    for diff in ['hard', 'normal']:
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-faction','legion'); localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','{diff}')")
        pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
        r = json.loads(pg.evaluate("""(()=>{ const took = {}, fixed = {};
          for (let i = 0; i < 20 * 60 * 10; i++) { update(0.05);
            const hq = hqOf(1); if (!hq) continue;
            for (const e of game.ents) if (e.ruin && (e.x - W / 2) * (hq.x - W / 2) > 0) {
              if (e.team === 1 && took[e.type] === undefined) took[e.type] = Math.round(game.time);
              if (e.team === 1 && fixed[e.type] === undefined && ruinWorks(e)) fixed[e.type] = Math.round(game.time); } }
          const hq = hqOf(1);
          const end = game.ents.filter(e => e.ruin && (e.x - W / 2) * (hq.x - W / 2) > 0).map(e => e.type + '/' + (e.team === 1 ? 'ashen' : 'other') + '/' + Math.round(100 * e.hp / e.maxHp) + '%');
          return JSON.stringify({ took, fixed, end }); })()"""))
        print(diff, r)
        t = r['took']
        check('barracks' in t, '%s: takes the jungle Barracks (%ss)' % (diff, t.get('barracks')))
        for k in ['power', 'radar']:
            check(k in t and t[k] - t.get('barracks', 0) <= 150, '%s: then the ruined %s within 2.5 minutes (%ss)' % (diff, k, t.get(k)))
            check(k in r['fixed'], '%s: and repairs the %s to working order (%ss)' % (diff, k, r['fixed'].get(k)))
        check(not errs, '%s: no page errors %s' % (diff, errs[:2])); pg.close()
    b.close()
print('PASS' if ok else 'FAIL')
