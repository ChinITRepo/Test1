# Plays Legion 3 "Into the Hills" by itself and records it to a video (sped up), or just plays it fast with --norec.
# A simple "player": deploys the Settler, builds Barracks, Power Plant, Refinery, War Factory, a second Refinery and Barracks
# (one at a time, once half the price is in hand), keeps both Barracks training Soldiers and Grenadiers and the War Factory
# Buggies, sends idle Extractors to ore, defends the base (the 0:35 ambush), then once it has 24 combat units attack-moves
# round the forests and the mountain to the Ashen base, waypoint by waypoint (waiting for stragglers), and finishes off
# whatever is left. The camera follows the fighting.
# Usage: python3 tools/play_legion3.py <game folder> <port> <video folder> [speed] [--norec]
import sys, os, glob, json, http.server, threading, functools, subprocess
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
args = [a for a in sys.argv[3:] if not a.startswith('--')]
out = args[0]; speed = int(args[1]) if len(args) > 1 else 4; record = '--norec' not in sys.argv
os.makedirs(out, exist_ok=True)
BOT = """(()=>{ const SPEED=%d; window.realUpdate=update; window.update=()=>{};   // the page's own loop only draws; we step it
  const WP=[[2300,1450],[1650,1250],[1300,820],[760,740],[560,480],[700,230],[1300,250],[1850,300],[2150,420],[2500,450],[2750,400]];
  const ORDER=['barracks','power','refinery','refinery','factory','barracks','power'];   // (two Refineries early: two Extractors' worth of income)
  const bot=window.bot={phase:'defend', i:0, b:0, log:[], wpAt:0, grenNext:false};
  const say=t=>bot.log.push(Math.round(game.time)+' '+t);
  const placeNear=(type,tx,ty)=>{ let best=null; const hq=hqOf(0);
    for(let k=0;k<400;k++){ const src=buildAreaSources(0)[Math.floor(Math.random()*buildAreaSources(0).length)]; const a=Math.random()*6.283, d=Math.random()*src.r;
      const x=src.x+Math.cos(a)*d, y=src.y+Math.sin(a)*d; if(!canPlace(0,type,x,y)) continue; const s=Math.hypot(x-tx,y-ty); if(!best||s<best.s) best={x,y,s}; }
    return best && placeBuilding(0,type,best.x,best.y); };
  const army0=()=>game.ents.filter(e=>e.team===0&&isCombat(e)&&e.hp>0&&e.type!=='engineer').length;
  const step=()=>{ if(game.over) return;
    const st=game.ents.find(e=>e.team===0&&e.type==='settler'); if(st && game.time>=11) deploy(st);
    const hq=hqOf(0); if(!hq) return;
    // build, one at a time, with half the price in hand
    if(bot.b<ORDER.length && hq.built && canStartBuilding(0) && game.credits[0]>=COST[ORDER[bot.b]]*0.5){
      const t=ORDER[bot.b]; const ore=game.ore.filter(o=>o.amount>0).sort((a,b)=>Math.hypot(a.x-hq.x,a.y-hq.y)-Math.hypot(b.x-hq.x,b.y-hq.y))[0];
      const [tx,ty]= t==='refinery'&&ore ? [ore.x,ore.y] : t==='factory'||t==='barracks' ? [hq.x-180,hq.y-60] : [hq.x+120,hq.y+120];
      if(placeNear(t,tx,ty)){ say('placed '+t); bot.b++; } }
    // train (not until a Refinery is finished: missions have no trickle income, and spending the $1,500 on troops first can leave the Refinery stuck unfinished)
    const refDone=game.ents.some(e=>e.team===0&&e.type==='refinery'&&e.built);
    const saving=bot.b<5 && game.credits[0]<COST[ORDER[bot.b]];   // (troops wait while it saves for its second Refinery and War Factory)
    for(const br of game.ents.filter(e=>e.team===0&&e.type==='barracks'&&e.built)) if(br.queue<2 && game.credits[0]>=60 && refDone && (!saving || army0()<10)){ const u=bot.grenNext&&unlocked(0,'grenadier')?'grenadier':'soldier'; if(produce(br,u)) bot.grenNext=!bot.grenNext; }
    for(const f of game.ents.filter(e=>e.team===0&&e.type==='factory'&&e.built)) if(f.queue<1 && refDone && !saving && game.ents.filter(e=>e.team===0&&e.type==='buggy').length < Math.max(2, army0()*0.35)) produce(f,'buggy');   // (about a third of the army)   // (Buggies whenever the War Factory is free, up to about a third of the army: it used to wait for $300 spare, which the Barracks never left)
    for(const x of game.ents.filter(e=>e.team===0&&e.type==='extractor'&&!e.order)){ const o=findOre(x.x,x.y,Infinity,0,false); if(o) startHarvest(x,o); }   // (as a player tapping ore: even ore not yet seen)
    const army=game.ents.filter(e=>e.team===0&&isCombat(e)&&e.hp>0&&e.type!=='engineer');
    const foes=game.ents.filter(e=>e.team===1&&e.hp>0&&(isUnit(e)||isBuilding(e))&&!isWallType(e.type));
    const seen=foes.filter(e=>visibleAt(e.x,e.y,0)&&!hiddenFrom(e,0));
    let camT=null;
    if(bot.phase==='defend'){
      const near=seen.filter(e=>isUnit(e)&&Math.hypot(e.x-hq.x,e.y-hq.y)<700);
      for(const u of army){ if(near.length){ if(!u.order||u.order.type!=='attack'){ const t=near.reduce((b,e)=>Math.hypot(e.x-u.x,e.y-u.y)<Math.hypot(b.x-u.x,b.y-u.y)?e:b); u.order={type:'attack',target:t.id}; } }
        else if(!u.order && Math.hypot(u.x-(hq.x-170),u.y-(hq.y-120))>120) u.order={type:'move',x:hq.x-170+(Math.random()-.5)*120,y:hq.y-120+(Math.random()-.5)*120}; }
      camT = near.length ? near[0] : hq;
      if(army.length>=35 && game.mission.ambushGone && !near.length){ bot.phase='attack'; bot.wpAt=game.time; say('attack with '+army.length); }
    } else {
      const [wx,wy]=WP[bot.i]; const at=army.filter(u=>Math.hypot(u.x-wx,u.y-wy)<240).length;
      if(bot.i<WP.length-1 && (at>=army.length*0.7 || game.time-bot.wpAt>70)){ bot.i++; bot.wpAt=game.time; say('waypoint '+bot.i+' army '+army.length); }
      const last=bot.i>=WP.length-1;
      const cx0=army.length?army.reduce((a,u)=>a+u.x,0)/army.length:WP[bot.i][0], cy0=army.length?army.reduce((a,u)=>a+u.y,0)/army.length:WP[bot.i][1];
      const target = last && foes.length ? foes.reduce((b,e)=>Math.hypot(e.x-cx0,e.y-cy0)<Math.hypot(b.x-cx0,b.y-cy0)?e:b) : null;
      for(const u of army){ const busy=u.order&&u.order.type==='attack'&&byId(u.order.target)&&byId(u.order.target).hp>0;
        if(busy) continue;
        if(target && visibleAt(target.x,target.y,0) && !hiddenFrom(target,0)){ if(!u.order||u.order.target!==target.id) u.order={type:'attack',target:target.id}; }
        else if(target){ if(!u.order||u.order.tx!==Math.round(target.x)) u.order={type:'attackmove',x:target.x,y:target.y,tx:Math.round(target.x)}; }   // (searching for one it can't see, as a player combing the forests would)
        else { const [tx,ty]=WP[bot.i]; if(!u.order||u.order.tx!==tx) u.order={type:'attackmove',x:tx+(Math.random()-.5)*90,y:ty+(Math.random()-.5)*90,tx}; } }
      if(army.length){ camT={x:army.reduce((a,u)=>a+u.x,0)/army.length, y:army.reduce((a,u)=>a+u.y,0)/army.length}; }
      if(army.length<6){ bot.phase='defend'; bot.i=0; say('back to defend'); }
    }
    if(camT){ cam.x+=(camT.x-cam.x)*0.2; cam.y+=(camT.y-cam.y)*0.2; clampCam(); }
  };
  window.advance=()=>{ for(let i=0;i<SPEED*4/3;i++){ realUpdate(0.05); if(i%%5===0) step(); } updateHUD(); draw(); };   // one video frame: SPEED x 1/15 s of game
  setZoom(0.8); })()""" % speed
frames = os.path.join(out, 'frames'); os.makedirs(frames, exist_ok=True)
for f in glob.glob(os.path.join(frames, '*.jpg')): os.remove(f)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 960, 'height': 600}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-campaign','legion3')"); pg.goto(url); pg.wait_for_timeout(1500)
    n = 0
    def shot():
        global n
        if record: pg.screenshot(path=os.path.join(frames, '%05d.jpg' % n), type='jpeg', quality=70)
        n += 1
    for _ in range(60): shot()   # the briefing, 4 s
    pg.click('#ovBtn'); pg.evaluate(BOT)
    while True:
        if record: pg.evaluate('advance()')
        else: pg.evaluate('for(let k=0;k<20;k++) advance()'); n += 19
        shot()
        if n % 75 == 0 and (pg.evaluate("!!game.over") or pg.evaluate("game.time") > 1500): break
    for _ in range(60): shot()   # the results screen, 4 s
    res = json.loads(pg.evaluate("""JSON.stringify({over:game.over, title:ui.ovTitle.textContent, text:ui.ovText.textContent, time:Math.round(game.time), you:game.stats[0], enemy:game.stats[1],
      made:game.track.made[0], lost:game.track.lost[0], money:Math.round(game.credits[0]), earned:game.stats[0].earned, left:game.ents.filter(e=>e.team===1&&e.hp>0&&!isWallType(e.type)&&(isUnit(e)||isBuilding(e))).map(e=>e.type), log:bot.log})"""))
    pg.evaluate("localStorage.removeItem('mini-rts-campaign')")
    b.close()
json.dump(res, open(os.path.join(out, 'result.json'), 'w'), indent=1)
print(json.dumps({k: res[k] for k in ('over', 'title', 'time', 'money', 'earned', 'made', 'lost', 'left')})); print('log', res['log']); print('errors', errs[:3])
if record:
    mp4 = os.path.join(out, 'legion3_playthrough.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '15', '-i', os.path.join(frames, '%05d.jpg'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '28', '-preset', 'veryfast', mp4], check=True)
    print('video', mp4, os.path.getsize(mp4) // 1024, 'KB', n, 'frames')
