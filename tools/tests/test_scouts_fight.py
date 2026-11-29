# v5.83: scouts fight each other (your call). Spectates Hard games (both sides computer) and watches the first minutes:
# whenever the two scouts are within sight of each other, each should be attacking the other. Also: a scout attacks a lone
# Buggy of yours (a player's scout), and gives up the chase when it gets away.
# Usage: python3 tests/test_scouts_fight.py <game folder> <port> [games]
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
n = int(sys.argv[3]) if len(sys.argv) > 3 else 4
ok = True
def check(cond, msg):
    global ok
    print(('  ok   ' if cond else '  FAIL ') + msg); ok = ok and cond
WATCH = """(()=>{ let met=null, fought=0, ignored=0, outcome=null, ids=null;
  for(let i=0;i<20*240 && !game.over;i++){ update(0.05);
    const sc=game.ents.filter(e=>e.role==='scout'&&e.hp>0&&isUnit(e));
    const a=sc.find(e=>e.team===0), b=sc.find(e=>e.team===1);
    if(a&&b){ const d=Math.hypot(a.x-b.x,a.y-b.y), sight=Math.min(STATS[a.type].sight,STATS[b.type].sight);
      if(d<sight-20){ if(!met){ met=Math.round(game.time); ids=[a.id,b.id,a.type,b.type]; }
        if(i%10===0){ const atk=(x,y)=>x.order&&x.order.type==='attack'&&x.order.target===y.id; if(atk(a,b)&&atk(b,a)) fought++; else ignored++; } } }
    if(ids&&!outcome){ const A=byId(ids[0]), B=byId(ids[1]); if(!A||A.hp<=0) outcome=ids[2]+' (blue) died'; else if(!B||B.hp<=0) outcome=ids[3]+' (red) died'; }
  }
  return JSON.stringify({met, fought, ignored, outcome, types: ids&&[ids[2],ids[3]]}); })()"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    met = 0
    for g in range(n):
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-difficulty','hard'); localStorage.setItem('mini-rts-faction','{['legion','ashen'][g%2]}'); localStorage.setItem('mini-rts-map','{['large','classic','huge','large'][g%4]}')")
        pg.goto(url); pg.wait_for_timeout(1200); pg.click('#menuSkirmish'); pg.click('#ovSpectate')
        r = json.loads(pg.evaluate(WATCH)); print(r)
        if r['met'] is not None:
            met += 1
            check(r['fought'] > 0 and r['fought'] >= r['ignored'], 'game %d: the scouts met at %ss and fought (%s of %s looks both attacking), %s' % (g + 1, r['met'], r['fought'], r['fought'] + r['ignored'], r['outcome']))
        check(not errs, 'game %d: no page errors %s' % (g + 1, errs[:2]))
        pg.close()
    print('scouts met in %d of %d games' % (met, n))
    # a lone Buggy of yours in the computer's scout's way: it goes for it
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-difficulty','hard'); localStorage.setItem('mini-rts-faction','legion'); localStorage.setItem('mini-rts-map','large')")
    pg.goto(url); pg.wait_for_timeout(1200); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(300)
    r = json.loads(pg.evaluate("""(()=>{ let sc=null; for(let i=0;i<20*120 && !sc;i++){ update(0.05); sc=game.ents.find(e=>e.team===1&&e.role==='scout'); }
      if(!sc) return JSON.stringify({none:true});
      const bg=spawn('buggy',0,sc.x+(sc.x>W/2?-120:120),sc.y); bg.order={type:'move',x:bg.x,y:bg.y};
      let went=false; for(let i=0;i<20*3;i++){ update(0.05); if(sc.order&&sc.order.type==='attack'&&sc.order.target===bg.id) went=true; }
      // then it gets away (far off): the scout lets it go
      bg.x = sc.x > W/2 ? 80 : W-80; bg.y = 80; for(let i=0;i<20*2;i++) update(0.05);
      const gaveUp = !(sc.order&&sc.order.type==='attack'&&sc.order.target===bg.id);
      return JSON.stringify({went, gaveUp, type: sc.type}); })()"""))
    print(r)
    check(r.get('went'), "the computer's scout (%s) goes for a lone Buggy of yours" % r.get('type'))
    check(r.get('gaveUp'), 'and gives up the chase once it gets away')
    check(not errs, 'no page errors %s' % errs[:2])
    b.close()
print('PASS' if ok else 'FAIL')
