# v5.94 (your call): the computer's Extractors under fire raise the alarm, and its idle units within 800 (busy ones within 300) come
# to drive off the raiders, and (your call, 'guard extractors properly') it posts field guards there: Hard 3, Normal 2, until 5 minutes
# after the last attack. It lost 32 of 34 Extractors in one of your games. Your Extractors are left to you.
# Usage: python3 tests/test_extractor_guard.py <game folder> <port> [seed]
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
JS = r"""(()=>{ for (let i=0;i<20*12;i++) update(0.05); const st=game.ents.find(e=>e.team===0&&e.type==='settler'); if (st) deploy(st); for (let i=0;i<20*4;i++) update(0.05); const myHq=hqOf(0); if (myHq) myHq.hp=myHq.maxHp=1e9;   // (your HQ can't fall, so the game runs on)
  for (let i=0;i<20*60*5;i++) update(0.05);   // 5 minutes of the computer building up
  const farFromBuildings=e=>!game.ents.some(b=>b.team===1&&isBuilding(b)&&!isWallType(b.type)&&Math.hypot(b.x-e.x,b.y-e.y)<560);
  let x=null; for (let k=0;k<20*90&&!x;k++){ update(0.05); x=game.ents.find(e=>e.team===1&&e.type==='extractor'&&farFromBuildings(e)); }
  const _unused=game.ents.filter(e=>e.team===1&&e.type==='extractor'&&e.order&&e.order.type==='harvest').sort((a,b)=>Math.hypot(b.x-hqOf(1).x,b.y-hqOf(1).y)-Math.hypot(a.x-hqOf(1).x,a.y-hqOf(1).y))[0];
  if (!x) return JSON.stringify({ found:false });
  const raiders=[0,1].map(i=>{ const b=spawn('buggy',0,x.x+70,x.y+i*25); b.hp=b.maxHp=1e9; b.order={type:'attack',target:x.id}; return b; });
  for (const u of game.ents) if (u.team===1&&isCombat(u)&&!u.air) { u.order=null; u.role=null; }   // (all idle, so only the alarm can send them)
  const near=game.ents.filter(u=>u.team===1&&isCombat(u)&&!u.air&&Math.hypot(u.x-x.x,u.y-x.y)>520&&Math.hypot(u.x-x.x,u.y-x.y)<780);
  let came=0, t=0; for (let i=0;i<20*4;i++){ update(0.05); t+=0.05; came=near.filter(u=>u.hp>0&&u.order&&raiders.some(r=>u.order.target===r.id||(u.order.type==='attackmove'&&Math.hypot(u.order.x-r.x,u.order.y-r.y)<200))).length; if (came>=2) break; }
  const spot={x:x.x,y:x.y}; for (const r of raiders) r.hp=0; update(0.05);
  // field guards: posted where it was raided, still there a minute on, gone 5 minutes after the last attack
  for (const u of game.ents) if (u.team===1&&isCombat(u)&&u.role==='fieldguard') u.role=null;
  for (let i=0;i<20*90;i++) update(0.05);   // (guards come from the next units out of its Barracks: usually within a minute or so)
  const guards=()=>game.ents.filter(u=>u.team===1&&u.hp>0&&u.role==='fieldguard');
  const g40=guards().length, near40=guards().filter(u=>Math.hypot(u.x-spot.x,u.y-spot.y)<160).length;
  for (let i=0;i<20*60;i++) update(0.05); const g100=guards().length;
  for (let i=0;i<20*180;i++) update(0.05); const g330=guards().length, over=!!game.over, tEnd=Math.round(game.time);
  // your own Extractor under fire: your idle troops are not ordered about
  const mx=game.ents.find(e=>e.team===0&&e.type==='extractor'); let mineMoved=0;
  if (mx) { const sq=[0,1,2].map(i=>spawn('soldier',0,mx.x-150+i*15,mx.y)); const r=spawn('buggy',1,mx.x+60,mx.y); r.hp=r.maxHp=1e9; r.order={type:'attack',target:mx.id};
    for (let i=0;i<20*2;i++) update(0.05); mineMoved=sq.filter(u=>u.order&&u.order.target===r.id&&u.order.defend).length; r.hp=0; }
  return JSON.stringify({ found:true, near: near.length, came, secs: +t.toFixed(1), mineMoved, over, tEnd, g40, near40, g100, g330 }); })()"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.add_init_script("(()=>{ let a=SEED; Math.random=()=>{ a|=0; a=a+0x6D2B79F5|0; let t=Math.imul(a^a>>>15,1|a); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; })()".replace('SEED', sys.argv[3] if len(sys.argv) > 3 else '12345'))   # (the same game every run; seed 12345 by default: on some games no Extractor goes 560+ out and there is nothing to test)
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-faction','legion'); localStorage.setItem('mini-rts-map','huge'); localStorage.setItem('mini-rts-difficulty','hard'); localStorage.removeItem('mini-rts-campaign')")
    pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    r = json.loads(pg.evaluate(JS)); print(r)
    check(r['found'], 'found one of the computer\'s Extractors out in the fields, 560+ from its buildings')
    check(r.get('near', 0) == 0 or r.get('came', 0) >= min(2, r.get('near', 0)), 'raided, its idle units 520-780 away (out of sight) come to drive off the raiders (%s of %s, in %s s)' % (r.get('came'), r.get('near'), r.get('secs')))
    check(r.get('g40', 0) >= 2 and r.get('near40', 0) >= 2, 'Hard posts 3 field guards at the raided spot (%s, %s of them there after 90 s)' % (r.get('g40'), r.get('near40')))
    check(r.get('g100', 0) >= 1 and r.get('g330', 9) == 0, 'they stay on (%s a minute later) and go back to its army 5 minutes after the last attack (%s left)' % (r.get('g100'), r.get('g330')))
    check(r.get('mineMoved', 0) == 0, 'your own Extractor raided: your idle troops are left alone (%s ordered)' % r.get('mineMoved'))
    check(not errs, 'no page errors %s' % errs[:2])
    b.close()
print('PASS' if ok else 'FAIL')
