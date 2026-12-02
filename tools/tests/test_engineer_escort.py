# v5.97 (your call): after the first 6 minutes, the computer's capture Engineer only heads out with at least 2 escorts close by;
# with none to hand it waits back at base instead of walking out alone. Here a ruin or Oil Derrick is up for capture at 6:30:
# first with every other unit on a job (so no escorts), then with 3 free units at home.
# Usage: python3 tests/test_engineer_escort.py <game folder> <port> [seed]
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
JS = r"""(()=>{ for (let i=0;i<20*12;i++) update(0.05); const st=game.ents.find(e=>e.team===0&&e.type==='settler'); if (st) deploy(st); for (let i=0;i<20*4;i++) update(0.05); const myHq=hqOf(0); if (myHq) myHq.hp=myHq.maxHp=1e9;
  for (let i=0;i<20*60*6.5;i++) update(0.05);
  const hq=hqOf(1);
  for (const u of game.ents) if (u.team===1&&isCombat(u)&&!u.air&&u.type!=='engineer') u.role='outpost';   // (all busy: no escorts to hand)
  const en=spawn('engineer',1,hq.x+30,hq.y+30); en.retake=true;
  let maxD=0, waited=false; for (let i=0;i<20*20;i++){ for (const u of game.ents) if (u.team===1&&isCombat(u)&&!u.air&&u.type!=='engineer'&&!u.role) u.role='outpost'; update(0.05); if (en.hp<=0) break; maxD=Math.max(maxD,Math.hypot(en.x-hq.x,en.y-hq.y)); waited = waited || !!en.waitingEscort; }
  const alone = { maxD: Math.round(maxD), waited, retake: !!en.retake, alive: en.hp>0 };
  for (const u of game.ents) if (u.team===1&&u.role==='outpost') u.role=null;
  const esc=[0,1,2].map(k=>spawn('soldier',1,en.x+20*k,en.y+20));
  let maxD2=0; for (let i=0;i<20*40;i++){ update(0.05); if (en.hp<=0) break; maxD2=Math.max(maxD2,Math.hypot(en.x-hq.x,en.y-hq.y)); }
  return JSON.stringify({ alone, escorted: { maxD: Math.round(maxD2), waiting: !!en.waitingEscort, order: en.order&&en.order.type, alive: en.hp>0, escortsNear: esc.filter(u=>u.hp>0&&Math.hypot(u.x-en.x,u.y-en.y)<300).length } }); })()"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.add_init_script("(()=>{ let a=SEED; Math.random=()=>{ a|=0; a=a+0x6D2B79F5|0; let t=Math.imul(a^a>>>15,1|a); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; })()".replace('SEED', sys.argv[3] if len(sys.argv) > 3 else '12345'))
    pg.goto(url); pg.evaluate("localStorage.clear(); localStorage.setItem('mini-rts-faction','ashen'); localStorage.setItem('mini-rts-map','huge'); localStorage.setItem('mini-rts-difficulty','hard')")
    pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    r = json.loads(pg.evaluate(JS)); print(r)
    a, e = r['alone'], r['escorted']
    check(a['waited'] and a['maxD'] < 320, 'no escorts to hand: the capture Engineer waits near base (went %s from its HQ at most)' % a['maxD'])
    check(e['maxD'] > a['maxD'] + 150, 'with escorts beside it, it heads out (%s from its HQ at most)' % e['maxD'])
    check(not errs, 'no page errors %s' % errs[:2])
    pg.evaluate("localStorage.clear()"); b.close()
print('PASS' if ok else 'FAIL')
