# Plays Legion 1 by itself and records it to a video (sped up). A simple "player": the army attack-moves round the
# mountains waypoint by waypoint (waiting for stragglers), the Engineers follow behind, and once the Ashen defenders near
# their HQ are down an Engineer goes in to capture it. The camera follows the army.
# The game is stepped by hand and a picture taken each step (15 a second of video), then ffmpeg joins them up.
# Usage: python3 tools/play_mission.py <game folder> <port> <video folder> [speed]
import sys, os, glob, json, http.server, threading, functools, subprocess
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
out = sys.argv[3]; speed = int(sys.argv[4]) if len(sys.argv) > 4 else 3
os.makedirs(out, exist_ok=True)
BOT = """(()=>{ const SPEED=%d; window.realUpdate=update; window.update=()=>{};   // the page's own loop only draws; we step it
  const WP=[[1100,2150],[450,2120],[300,1650],[900,1600],[1690,1560],[1690,900],[1690,230],[900,200],[280,250],[260,800],[700,800],[1150,700]];
  const bot=window.bot={i:0, log:[]};
  const step=()=>{ if(game.over) return;
    const army=game.ents.filter(e=>e.team===0&&isCombat(e)&&e.hp>0), eng=game.ents.filter(e=>e.team===0&&e.type==='engineer'&&e.hp>0);
    const hq=game.ents.find(e=>e.type==='hq'&&e.team===1);
    if(army.length){
      const [wx,wy]=WP[bot.i]; const near=army.filter(u=>Math.hypot(u.x-wx,u.y-wy)<220).length;
      if(near>=army.length*0.7 && bot.i<WP.length-1){ bot.i++; bot.log.push([Math.round(game.time), bot.i, army.length]); }
      const [tx,ty]=WP[bot.i];
      for(const u of army){ const busy=u.order&&u.order.type==='attack'; if(!busy && (!u.order||u.order.tx!==tx)) u.order={type:'attackmove',x:tx+(Math.random()-0.5)*80,y:ty+(Math.random()-0.5)*80,tx}; }
      const cx=army.reduce((a,u)=>a+u.x,0)/army.length, cy=army.reduce((a,u)=>a+u.y,0)/army.length;
      cam.x+=(cx-cam.x)*0.25; cam.y+=(cy-cam.y)*0.25; clampCam();
      // Engineers: a waypoint behind the army, until the HQ is safe to take
      const foesNearHq=hq?game.ents.filter(e=>e.team===1&&isCombat(e)&&e.hp>0&&Math.hypot(e.x-hq.x,e.y-hq.y)<450).length:0;
      for(const en of eng){
        if(hq && bot.i>=WP.length-2 && foesNearHq===0){ if(!en.order||en.order.type!=='capture') en.order={type:'capture',target:hq.id}; }
        else { const [bx,by]=WP[Math.max(0,bot.i-1)]; if(!en.order||en.order.tx!==bx) en.order={type:'move',x:bx,y:by,tx:bx}; }
      }
    } else if(eng.length && hq){ for(const en of eng) if(!en.order||en.order.type!=='capture') en.order={type:'capture',target:hq.id}; }
  };
  window.advance=()=>{ for(let i=0;i<SPEED*4/3;i++){ realUpdate(0.05); } step(); updateHUD(); draw(); };   // one video frame: SPEED x 1/15 s of game
  setZoom(0.85); })()""" % speed
frames = os.path.join(out, 'frames'); os.makedirs(frames, exist_ok=True)
for f in glob.glob(os.path.join(frames, '*.jpg')): os.remove(f)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 960, 'height': 600}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-campaign','legion1')"); pg.goto(url); pg.wait_for_timeout(1500)
    n = 0
    def shot():
        global n
        pg.screenshot(path=os.path.join(frames, '%05d.jpg' % n), type='jpeg', quality=70); n += 1
    for _ in range(45): shot()   # the briefing, 3 s
    (pg.click('#menuSkirmish') if pg.is_visible('#menuSkirmish') else None, pg.click('#ovBtn')); pg.evaluate(BOT)
    while n < 15 * 600:
        pg.evaluate('advance()'); shot()
        if n % 75 == 0 and (pg.evaluate("!!game.over") or pg.evaluate("game.time") > 900): break
    for _ in range(60): shot()   # the results screen, 4 s
    res = json.loads(pg.evaluate("""JSON.stringify({over:game.over, title:ui.ovTitle.textContent, text:ui.ovText.textContent, time:Math.round(game.time), you:game.stats[0], enemy:game.stats[1], lost:game.track.lost[0], made1:game.track.made[1], waypoints:bot.log, left:game.ents.filter(e=>e.team===0&&isUnit(e)).map(e=>e.type), cannons:game.ents.filter(e=>e.type==='cannon').map(e=>[Math.round(e.x),Math.round(e.y),e.team])})"""))
    pg.evaluate("localStorage.removeItem('mini-rts-campaign')")
    b.close()
json.dump(res, open(os.path.join(out, 'result.json'), 'w'), indent=1); print(json.dumps({k: res[k] for k in ('over', 'title', 'text', 'time', 'lost', 'made1', 'left', 'cannons')})); print('errors', errs[:3])
mp4 = os.path.join(out, 'legion1_playthrough.mp4')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '15', '-i', os.path.join(frames, '%05d.jpg'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '28', '-preset', 'veryfast', mp4], check=True)
print('video', mp4, os.path.getsize(mp4) // 1024, 'KB', n, 'frames')
