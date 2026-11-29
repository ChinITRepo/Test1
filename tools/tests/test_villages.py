# v5.76: a captured village gives 4 Civilians (it was 2 from each house); on Easy and Normal the computer's Engineers only
# go for villages (and ruins) on its own half of the map, Hard still goes anywhere; an Extractor costs $350.
# Usage: python3 tests/test_villages.py <game folder> <port>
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
    res = {}
    for diffc in ['normal', 'hard']:
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','{diffc}'); localStorage.setItem('mini-rts-faction','legion'); localStorage.removeItem('mini-rts-campaign'); localStorage.removeItem('mini-rts-sandbox')")
        pg.goto(url); pg.wait_for_timeout(1200); (pg.click('#menuSkirmish') if pg.is_visible('#menuSkirmish') else None, pg.click('#ovBtn'))
        res[diffc] = json.loads(pg.evaluate("""(()=>{ for(const t of [0,1]) deploy(game.ents.find(e=>e.team===t&&e.type==='settler')); const U=n=>{for(let i=0;i<n;i++) update(0.05)}; U(5);
          const h0=hqOf(0), h1=hqOf(1); h0.hp=h0.maxHp=1e9; h1.hp=h1.maxHp=1e9; game.time=600; game.credits[1]=1e5;
          for(const f of fog[1].exp.keys()) fog[1].exp[f]=1;
          const side=d=>(d.x-W/2)*(h1.x-W/2)>0?'theirs':'yours';
          let k=0, civ=null; while(k<20*300){ game.credits[1]=Math.max(game.credits[1],5e4); for(const u of game.ents) if(u.team===0&&isUnit(u)) u.hp=0; U(1); k++;
            if(civ===null){ const d=game.ents.find(d=>d.type==='derrick'&&d.team===1); if(d){ U(10); civ=game.ents.filter(e=>e.type==='civilian'&&e.team===1).length; } } }
          return JSON.stringify({derricks:game.ents.filter(d=>d.type==='derrick').map(d=>({side:side(d), team:d.team})), civ, extractorCost:COST.extractor}); })()"""))
        print(diffc, res[diffc]); check(not errs, '%s: no page errors %s' % (diffc, errs[:3])); pg.close()
    n, h = res['normal'], res['hard']
    check(n['civ'] == 4, 'a village the computer takes gives it 4 Civilians (%s)' % n['civ'])
    check(all(d['team'] == 1 for d in n['derricks'] if d['side'] == 'theirs') and not any(d['team'] == 1 for d in n['derricks'] if d['side'] == 'yours'), 'Normal: the computer takes the village on its half and leaves yours alone: %s' % n['derricks'])
    check(any(d['team'] == 1 for d in h['derricks'] if d['side'] == 'yours'), 'Hard: it still goes for the one on your half too: %s' % h['derricks'])
    check(n['extractorCost'] == 350, 'an Extractor costs $350')
    b.close()
print('PASS' if ok else 'FAIL')
