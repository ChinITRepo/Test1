# v5.78: two computer behaviours. The Ashen post their Stalkers in deep forest on their own half, near the way between
# the bases, two to a post (Easy 2, Normal 4, Hard 6 Stalkers), and they hold their spot. The Legion load infantry into
# their Bulwarks at home, ride out with the wave, and let them out when enemies are close.
# Usage: python3 tests/test_ai_forest_bulwark.py <game folder> <port> [picture folder]
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
pics = sys.argv[3] if len(sys.argv) > 3 else None
ok = True
def check(cond, msg):
    global ok
    print(('  ok   ' if cond else '  FAIL ') + msg); ok = ok and cond
def page(b, mine, diffc):
    pg = b.new_page(viewport={'width': 900, 'height': 600}, device_scale_factor=2); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','{diffc}'); localStorage.setItem('mini-rts-faction','{mine}'); localStorage.removeItem('mini-rts-campaign'); localStorage.removeItem('mini-rts-sandbox')")
    pg.goto(url); pg.wait_for_timeout(1200); pg.click('#menuSkirmish'); pg.click('#ovBtn')
    pg.evaluate("(()=>{ for(const t of [0,1]) deploy(game.ents.find(e=>e.team===t&&e.type==='settler')); window.U=n=>{for(let i=0;i<n;i++) update(0.05)}; U(5); const h=hqOf(0); h.hp=h.maxHp=1e9; })()")
    return pg, errs
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    # the Ashen computer (you play the Legion), Hard
    pg, errs = page(b, 'legion', 'hard')
    r = json.loads(pg.evaluate("""(()=>{ let k=0, best=null; while(k<20*600){ U(20); k+=20; }
      const posts=game.ai.forestPosts||[], h1=hqOf(1), h0=hqOf(0);
      const st=game.ents.filter(e=>e.team===1&&e.type==='stalker');
      const atPost=st.filter(u=>u.role==='forest' && terrainAt(u.x,u.y)===T.FOREST && posts.some(p=>Math.hypot(p.x-u.x,p.y-u.y)<70));
      return JSON.stringify({posts:posts.map(p=>({x:Math.round(p.x),y:Math.round(p.y), own: Math.hypot(p.x-h1.x,p.y-h1.y) < Math.hypot(p.x-h0.x,p.y-h0.y)})), made:game.track.made[1].stalker||0, alive:st.length, roles:st.map(u=>u.role), atPost:atPost.length}); })()"""))
    print(r)
    check(len(r['posts']) >= 2 and all(p['own'] for p in r['posts']), 'the Ashen pick forest posts on their own half: %s' % r['posts'])
    check(r['made'] >= 4, 'Hard Ashen train Stalkers to hold them (%d made)' % r['made'])
    check(r['atPost'] >= 2 and r['atPost'] >= r['alive'] - 2, 'their Stalkers stand in the forest posts: %d of %d alive (%s)' % (r['atPost'], r['alive'], r['roles']))
    if pics:
        pg.evaluate("(()=>{ const u=game.ents.find(e=>e.team===1&&e.type==='stalker'&&e.role==='forest'); game.sandbox=true; U(2); if(u){ cam.x=u.x; cam.y=u.y; } setZoom(1.6); clampCam(); game.paused=true; })()")
        pg.wait_for_timeout(400); pg.screenshot(path=f'{pics}/ai_forest_stalkers.png')
    check(not errs, 'no page errors (Ashen) %s' % errs[:3]); pg.close()
    # the Legion computer (you play the Ashen), Hard: its Bulwarks take infantry on, and let them out by the enemy
    pg, errs = page(b, 'ashen', 'hard')
    r = json.loads(pg.evaluate("""(()=>{ window.unloads=[]; const orig=unloadCarrier; window.unloadCarrier=(c,h)=>{ const n=orig(c,h); if(c.team===1 && !h) unloads.push({t:Math.round(game.time), n}); return n; };
      let k=0, maxCargo=0, rode=0; const h0=hqOf(0);
      for(let i=0;i<6;i++){ const d=spawn('soldier',0,h0.x+150+i*14,h0.y-120); d.hp=d.maxHp=1e9; d.passive=true; d.cooldown=1e9; }   // something for its waves to meet
      while(k<20*900){ U(20); k+=20; for(const c of game.ents) if(c.team===1&&c.type==='bulwark'){ const n=(c.cargo||[]).length; maxCargo=Math.max(maxCargo,n); if(n>0) rode++; } }
      return JSON.stringify({bulwarks:game.track.made[1].bulwark||0, maxCargo, rode, unloads, waves:game.ai.wavesSent||0}); })()"""))
    print(r)
    check(r['bulwarks'] >= 1 and r['maxCargo'] >= 3, 'the Legion fill their Bulwarks with infantry: %d Bulwarks, up to %d aboard' % (r['bulwarks'], r['maxCargo']))
    check(len(r['unloads']) >= 1 and sum(u['n'] for u in r['unloads']) >= 3, 'and let them out to fight when enemies are close: %s' % r['unloads'][:5])
    check(not errs, 'no page errors (Legion) %s' % errs[:3]); pg.close()
    b.close()
print('PASS' if ok else 'FAIL')
