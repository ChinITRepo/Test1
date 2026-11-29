# Not a test: watches spectated Hard games on Large and counts Extractors that make no progress for over 8 s (not mining,
# unloading or waiting their turn), and how many of those were by a Refinery or a gate. v5.78 baseline before the jam fix:
# 30 and 22 a 15-minute game (11 and 14 at Refineries); after: 11 and 13 (4 and 3). Usage: python3 tools/watch_jams.py <game folder> <port>
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for mp, size, seed in [('large','large',1), ('large','large',2)]:
        pg = b.new_page(); url=f'http://127.0.0.1:{sys.argv[2]}/index.html'
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-map','{mp}'); localStorage.setItem('mini-rts-rsize','{size}'); localStorage.setItem('mini-rts-seed','{seed}'); localStorage.setItem('mini-rts-difficulty','hard'); localStorage.setItem('mini-rts-faction','legion')")
        pg.goto(url); pg.wait_for_timeout(1500); pg.click('#menuSkirmish'); pg.click('#ovSpectate')
        print(mp, seed, pg.evaluate("""(()=>{ const st={}, episodes=[];
          for(let i=0;i<20*900 && !game.over;i++){ update(0.05); if(i%10) continue;
            for(const e of game.ents){ if(e.type!=='extractor') continue; const ph=e.order?(e.order.phase||e.order.type):'idle';
              const busy=['mining','unloading','docking','undocking'].includes(ph) || ph==='idle' || (e.order&&e.order.waiting);
              const s=st[e.id]||(st[e.id]={x:e.x,y:e.y,t:game.time,logged:false});
              if(busy || Math.hypot(e.x-s.x,e.y-s.y)>25){ st[e.id]={x:e.x,y:e.y,t:game.time,logged:false}; continue; }
              if(!s.logged && game.time-s.t>8){ s.logged=true;
                const gate=game.ents.find(g=>g.type==='gate'&&Math.hypot(g.x-e.x,g.y-e.y)<90), ref=game.ents.find(r=>r.type==='refinery'&&r.team===e.team&&edgeDist(e.x,e.y,r)<90);
                const near=game.ents.filter(o=>o!==e&&isUnit(o)&&Math.hypot(o.x-e.x,o.y-e.y)<45).map(o=>o.type+(o.team===e.team?'':'(foe)'));
                episodes.push({t:Math.round(game.time), team:e.team, phase:ph, x:Math.round(e.x), y:Math.round(e.y), gate:gate?(gate.team===e.team?'own':'foe'):null, refinery:!!ref, near}); } } }
          return JSON.stringify({secs:Math.round(game.time), over:game.over, n:episodes.length, atRef:episodes.filter(e=>e.refinery).length, atGate:episodes.filter(e=>e.gate).length}); })()"""))
        pg.close()
    b.close()
