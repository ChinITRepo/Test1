# v5.89: Legion 3's build lists (your call): the HQ offers Power Plant, Refinery, Barracks, War Factory; the Barracks Soldier,
# Grenadier, Engineer; the War Factory the Scout Buggy. Saves <out prefix>_hq.png, _barracks.png, _factory.png.
# Usage: python3 tests/pic_legion3_build.py <game folder> <port> <out prefix>
import sys, http.server, threading, functools
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
out = sys.argv[3]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 900, 'height': 600}, device_scale_factor=2)
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-campaign','legion3')"); pg.goto(url); pg.wait_for_timeout(1100); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    pg.evaluate("""(()=>{ for(let i=0;i<20*12;i++) update(0.05); const st=game.ents.find(e=>e.team===0&&e.type==='settler'); deploy(st); for(let i=0;i<20*4;i++) update(0.05);
      const hq=hqOf(0); game.credits[0]=5000;
      const mk=(t,dx,dy)=>{ const x=spawn(t,0,hq.x+dx,hq.y+dy); x.built=true; x.progress=1; x.hp=x.maxHp; return x; };
      window.__b={ hq: hq.id, barracks: mk('barracks',-190,-40).id, factory: mk('factory',190,-40).id }; mk('power',0,-170); mk('refinery',-60,190);
      for(let i=0;i<10;i++) update(0.05); cam.x=hq.x; cam.y=hq.y; clampCam(); })()""")
    for k in ['hq', 'barracks', 'factory']:
        pg.evaluate(f"(()=>{{ game.selected=new Set([__b.{k}]); updateHUD(); }})()"); pg.wait_for_timeout(300)
        pg.screenshot(path=f'{out}_{k}.png')
    b.close()
