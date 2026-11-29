# v5.76: Missile Turret $750 (was 600), full damage to infantry (was half), 12 s to build (was 10); the Cannon builds in 8 s like the
# Machine Gun (was 10). Usage: python3 tests/test_turret_tweaks.py <game folder> <port>
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); pg = b.new_page()
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-faction','legion'); localStorage.setItem('mini-rts-map','large')"); pg.goto(url); pg.wait_for_timeout(1200); (pg.click('#menuSkirmish') if pg.is_visible('#menuSkirmish') else None, pg.click('#ovBtn'))
    r = json.loads(pg.evaluate("""(()=>{ runAI=()=>{}; for(const t of [0,1]) deploy(game.ents.find(e=>e.team===t&&e.type==='settler')); for(let i=0;i<5;i++) update(0.05);
      const h=hqOf(0); game.credits[0]=1e5; for(const [t,dx] of [['barracks',-200],['factory',220],['radar',200]]){ const e=spawn(t,0,h.x+dx,h.y+60); e.built=true; e.progress=1; e.hp=e.maxHp; }
      const en=spawn('engineer',0,h.x,h.y+150); game.selected=new Set([en.id]); updateHUD();
      // a Missile Turret's salvo at a Soldier: full damage now (35 each)
      const x=h.x+400, y=h.y-300; const t=spawn('missile',0,x,y); t.built=true; t.progress=1; t.hp=t.maxHp; const s=spawn('soldier',1,x+150,y); s.hp=s.maxHp=1e6; s.passive=true; s.cooldown=1e9;
      for(const f of fog){f.vis.fill(1);f.exp.fill(1);} let k=0; while(k<20*3 && s.hp===1e6){ s.order=null; s.x=x+150; s.y=y; update(0.05); k++; } for(let i=0;i<20;i++){ s.order=null; update(0.05); }
      return JSON.stringify({label:ui.missile.textContent, cost:COST.missile, mgBuild:STATS.mg.buildTime, cannonBuild:STATS.cannon.buildTime, missileBuild:STATS.missile.buildTime, salvoDmg:Math.round(1e6-s.hp)}); })()"""))
    print(r); b.close()
ok = r['label'] == 'Missile $750' and r['cost'] == 750 and r['salvoDmg'] == 70 and r['cannonBuild'] == r['mgBuild'] == 8 and r['missileBuild'] == 12
print('  ok   ' if ok else '  FAIL ', 'Missile $750, a salvo does the full 70 to a Soldier, Cannon builds in 8 s like the Machine Gun, Missile in 12 s'); print('PASS' if ok else 'FAIL')
