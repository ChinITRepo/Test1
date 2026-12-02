# v5.93 (your report and Legion 2 game, 2 Dec): units can't see through rock. When a building is attacked, your units on the move
# only drop what they're doing to chase the attacker if there's no rock between them and it (with the whole map in view they used to
# run round the mountain after it); idle units still come. An enemy walking near your buildings only raises the alarm with a clear line.
# Usage: python3 tests/test_no_see_through_rock.py <game folder> <port>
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
JS = r"""(()=>{ const M=game.mission; M.later=[]; M.wave=99; for (const e of game.ents) if (e.team===1 && isUnit(e)) e.hp=0; update(0.05);
  const hq=hqOf(0); const out={};
  const ok=(x,y)=>x>20&&y>20&&x<W-20&&y<H-20&&walkable(terrainAt(x,y))&&siteIsFree(x,y,10);
  // an enemy spot near the HQ, a squad spot within 280 of the HQ with rock between them, and one with a clear line
  let foeAt=null, hidSq=null, clrSq=null;
  for (let r=150; r<=420 && !hidSq; r+=15) for (let a=0; a<6.28 && !hidSq; a+=0.2) { const fx=hq.x+Math.cos(a)*r, fy=hq.y+Math.sin(a)*r; if (!ok(fx,fy)) continue;
    let h=null, c=null;
    for (let r2=120; r2<=280; r2+=15) for (let b=0; b<6.28; b+=0.2) { const x=hq.x+Math.cos(b)*r2, y=hq.y+Math.sin(b)*r2; if (!ok(x,y)) continue;
      if (!h && [[-20,-20],[0,0],[20,0],[0,20],[20,20],[-20,20],[20,-20]].every(([dx,dy])=>!clearShot(x+dx,y+dy,fx,fy))) h={x,y}; if (!c && clearShot(x,y,fx,fy) && Math.hypot(x-fx,y-fy)>150) c={x,y}; }
    if (h && c) { foeAt={x:fx,y:fy}; hidSq=h; clrSq=c; } }
  out.found=!!foeAt; if (!foeAt) return JSON.stringify(out);
  const mine=()=>game.ents.filter(e=>e.team===0&&e.type==='soldier');
  const squad=(p)=>{ for (const u of mine()) u.hp=0; update(0.05); const us=[]; for (let i=0;i<4;i++) us.push(spawn('soldier',0,p.x+(i%2)*14,p.y+Math.floor(i/2)*14)); return us; };
  const away={x:hq.x, y:hq.y+hq.size/2+60};
  const run=(p, idle, dest)=>{ const us=squad(p); const to=dest||away; for (const u of us) u.order= idle ? null : {type:'move', x:to.x, y:to.y, given: game.time-10};
    const f=spawn('soldier',1,foeAt.x,foeAt.y); f.passive=true; f.hp=f.maxHp=1e9;
    for (let i=0;i<20;i++){ f.x=foeAt.x; f.y=foeAt.y; f.order=null; hq.hitAt=game.time; hq.hitBy=f.id; update(0.05); }
    const n=us.filter(u=>u.hp>0&&u.order&&(u.order.target===f.id||u.order.type==='attackmove'||u.order.defend)).length; f.hp=0; update(0.05); return n; };
  const dx=hidSq.x-foeAt.x, dy=hidSq.y-foeAt.y, dl=Math.hypot(dx,dy); let back=null;
  for (let k=200; k>=40 && !back; k-=20) { const x=hidSq.x+dx/dl*k, y=hidSq.y+dy/dl*k; if (ok(x,y)) back={x,y}; }
  out.movingHidden=run(hidSq,false,back||hidSq);   // on the move, staying behind the rock from the attacker: carry on
  out.movingClear=run(clrSq,false);    // on the move, a clear line to the attacker: come
  out.idleHidden=run(hidSq,true);      // idle, rock in between: come all the same (the HQ is being hit)
  return JSON.stringify(out); })()"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-campaign','legion2')"); pg.goto(url); pg.wait_for_timeout(1100); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    r = json.loads(pg.evaluate(JS)); print(r)
    check(r['found'], 'found an attacker spot near the Headquarters with rock between it and one squad spot, and a clear line to another')
    check(r['movingHidden'] == 0, 'the HQ under attack: a squad on the move with rock between it and the attacker carries on (%d of 4 went after it)' % r['movingHidden'])
    check(r['movingClear'] >= 3, 'a squad on the move with a clear line to the attacker comes to help (%d of 4)' % r['movingClear'])
    check(r['idleHidden'] >= 3, 'an idle squad comes even from behind the rock: the HQ is being hit (%d of 4)' % r['idleHidden'])
    check(not errs, 'no page errors %s' % errs[:2])
    b.close()
print('PASS' if ok else 'FAIL')
