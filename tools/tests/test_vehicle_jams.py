# v5.78: vehicles stuck nose to nose (your report: Extractors bashing into each other at a gate for a long time). Two
# Extractors meeting head-on, five crossing through the same spot, and two meeting in the gateway of their own gate:
# how long until they're all through.
# Usage: python3 tests/test_vehicle_jams.py <game folder> <port>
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
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-faction','legion')"); pg.goto(url); pg.wait_for_timeout(1000)
    (pg.click('#menuSkirmish') if pg.is_visible('#menuSkirmish') else None, pg.click('#ovBtn'))
    r = json.loads(pg.evaluate("""(()=>{ runAI=()=>{}; for(const t of [0,1]) deploy(game.ents.find(e=>e.team===t&&e.type==='settler')); const U=n=>{for(let i=0;i<n;i++) update(0.05)}; U(5);
      for(const u of game.ents.filter(e=>isUnit(e))) u.hp=0; U(2);
      const open=r=>{ for(let k=0;k<6000;k++){ const x=400+Math.random()*(W-800), y=400+Math.random()*(H-800); let good=true; for(let d=-r;d<=r&&good;d+=20) for(let e=-r;e<=r&&good;e+=20) if(terrainAt(x+d,y+e)!==T.GRASS||elevAt(x+d,y+e)) good=false; if(good && !game.ents.some(o=>Math.hypot(o.x-x,o.y-y)<r+120)) return {x,y}; } };
      const run=(list, secs)=>{ let k=0; while(k<20*secs && list.some(([u,tx,ty])=>u.order)){ for(const [u] of list) u.hp=u.maxHp; U(1); k++; } return list.every(([u])=>!u.order) ? +(k/20).toFixed(1) : null; };
      const kill=list=>{ for(const [u] of list) u.hp=0; U(2); };
      const out={};
      // head-on, 10 times at random spots
      out.headOn=[]; for(let n=0;n<10;n++){ const s=open(170); const a=spawn('extractor',0,s.x-150,s.y), c=spawn('extractor',0,s.x+150,s.y+(n%3-1)*4);
        a.order={type:'move',x:s.x+150,y:s.y}; c.order={type:'move',x:s.x-150,y:s.y}; const L=[[a],[c]]; out.headOn.push(run(L,40)); kill(L); }
      // five crossing the same spot (a star), 5 times
      out.star=[]; for(let n=0;n<5;n++){ const s=open(190); const L=[]; for(let i=0;i<5;i++){ const ang=i/5*Math.PI*2, u=spawn('extractor',0,s.x+Math.cos(ang)*170,s.y+Math.sin(ang)*170); u.order={type:'move',x:s.x-Math.cos(ang)*170,y:s.y-Math.sin(ang)*170}; L.push([u]); } out.star.push(run(L,60)); kill(L); }
      // two meeting in their own gate: a wall across with a gate in it
      out.gate=[]; for(let n=0;n<6;n++){ const s=open(170); const ws=[]; for(let dx=-200;dx<=200;dx+=TC){ if(Math.abs(dx)<=GATE_HALF) continue; const w=spawn('wall',0,s.x+dx,s.y); ws.push(w); } const g=spawn('gate',0,s.x,s.y); g.built=true; bldDirty=true; U(1);
        const a=spawn('extractor',0,s.x+(n%2?8:-8),s.y-140), c=spawn('extractor',0,s.x,s.y+140); a.order={type:'move',x:s.x,y:s.y+150}; c.order={type:'move',x:s.x,y:s.y-150}; const L=[[a],[c]]; out.gate.push(run(L,40)); kill(L); for(const w of [...ws,g]) w.hp=0; U(2); }
      return JSON.stringify(out); })()"""))
    print(r)
    def stats(xs): ok_ = [x for x in xs if x is not None]; return (len(ok_), len(xs), max(ok_) if ok_ else None)
    for k, lim in [('headOn', 12), ('star', 20), ('gate', 14)]:
        n, tot, worst = stats(r[k])
        check(n == tot and worst <= lim, '%s: %d of %d got through, the slowest in %s s (limit %d)' % (k, n, tot, worst, lim))
    check(not errs, 'no page errors %s' % errs[:3])
    b.close()
print('PASS' if ok else 'FAIL')
