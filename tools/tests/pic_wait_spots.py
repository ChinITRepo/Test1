# v5.83: where the computer's waiting units stand (your call: spread over its entrances, just outside them, the bridge to
# the middle and nearby forests, instead of one clump). Spectates a Hard game to the given minute and prints the spots and
# who is at each; with a picture folder, saves the computer's base with the spots ringed.
# Usage: python3 tests/pic_wait_spots.py <game folder> <port> <map: large|classic|huge|random> [seed] [minutes] [picture folder]
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
mp = sys.argv[3]; seed = sys.argv[4] if len(sys.argv) > 4 else '1'; mins = float(sys.argv[5]) if len(sys.argv) > 5 else 9; pics = sys.argv[6] if len(sys.argv) > 6 else None
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 1200, 'height': 800}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url)
    st = f"localStorage.setItem('mini-rts-difficulty','hard'); localStorage.setItem('mini-rts-faction','legion');"
    st += (f"localStorage.setItem('mini-rts-map','random'); localStorage.setItem('mini-rts-rsize','huge'); localStorage.setItem('mini-rts-seed','{seed}');" if mp == 'random' else f"localStorage.setItem('mini-rts-map','{mp}');")
    pg.evaluate(st); pg.goto(url); pg.wait_for_timeout(1500); pg.click('#menuSkirmish'); pg.click('#ovSpectate')
    SNAP = """(()=>{ const out=[]; for(const t of [1,0]){ const ai=t===1?game.ai:game.ai0; const w=ai.waitSpots; if(!w) { out.push({team:t, none:true, spots:[]}); continue; }
      const units=game.ents.filter(e=>e.team===t&&isUnit(e)&&e.hp>0&&isCombat(e));
      out.push({team:t, spots:w.list.map((o,i)=>({kind:o.kind, x:Math.round(o.x), y:Math.round(o.y), veh:o.veh,
        units: units.filter(u=>u.wait===i&&!u.role).map(u=>u.type), near: units.filter(u=>u.wait===i&&!u.role&&Math.hypot(u.x-o.x,u.y-o.y)<90).length})),
        roles: units.reduce((m,u)=>(m[u.role||'waiting']=(m[u.role||'waiting']||0)+1,m),{}), t: Math.round(game.time)}); } return JSON.stringify(out); })()"""
    RING = """((spots)=>{ document.querySelectorAll('.__ring').forEach(d=>d.remove()); const s=scale(), cv=document.querySelector('canvas'), k=cv.getBoundingClientRect().width/scr.w;
      for(const o of spots){ const x=((o.x-cam.x)*s+scr.w/2)*k, y=((o.y-cam.y)*s+scr.h/2)*k, r=90*s*k; const d=document.createElement('div'); d.className='__ring';
        d.style.cssText=`position:fixed;left:${x-r}px;top:${y-r}px;width:${2*r}px;height:${2*r}px;border:3px dashed ${o.kind==='forest'?'#7CFC00':o.kind==='bridge'?'#00E5FF':o.kind==='outside'?'#FFD400':'#FFFFFF'};border-radius:50%;z-index:99;pointer-events:none;color:#fff;font:bold 13px sans-serif;text-shadow:0 0 3px #000;display:flex;align-items:flex-start;justify-content:center`;
        d.textContent=o.kind; document.body.appendChild(d);} })"""
    best = {0: -1, 1: -1}; last = None
    t = 0
    while t < mins * 60:
        step = 10 if t >= 360 else 360
        pg.evaluate(f"for(let i=0;i<20*{step} && !game.over;i++) update(0.05)"); t += step
        if t < 360: continue
        r = json.loads(pg.evaluate(SNAP)); last = r
        for side in r:
            if side.get('none') or not side['spots']: continue
            score = sum(sp['near'] for sp in side['spots'])
            if score > best[side['team']]:
                best[side['team']] = score
                print('%d:%02d team %d at their spots %d: %s' % (t // 60, t % 60, side['team'], score, json.dumps([[sp['kind'], sp['near'], sp['units']] for sp in side['spots']])), flush=True)
                if pics:
                    xs = [q['x'] for q in side['spots']]; ys = [q['y'] for q in side['spots']]
                    pg.evaluate(f"(()=>{{ cam.x={(max(xs)+min(xs))/2}; cam.y={(max(ys)+min(ys))/2}; setZoom(Math.min(1.2, Math.min(scr.w/({max(xs)-min(xs)}+450), scr.h/({max(ys)-min(ys)}+450))/(scr.h/640))); clampCam(); }})()")
                    pg.evaluate(RING + '(' + json.dumps(side['spots']) + ')'); pg.wait_for_timeout(500)
                    pg.screenshot(path=f"{pics}/wait_spots_team{side['team']}.png"); pg.evaluate("document.querySelectorAll('.__ring').forEach(d=>d.remove())")
    for side in last or []: print(json.dumps(side))
    print('errors:', errs[:3])
    b.close()
