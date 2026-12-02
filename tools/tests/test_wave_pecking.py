# v5.97 (your call: a pecking order): when a wave is due but too few units are free, the computer takes units off its standing jobs,
# least important first: outposts, forest posts, hills, Derrick garrisons, field guards, then entrance guards (2 stay); HQ guards never go.
# Here, 5 minutes into a Hard game, every unit is given a job (4 outposts, 4 hill, 4 entrance guards, 3 HQ guards) and a wave of 10 is made due:
# it should still go, with the outposts and hills, 2 guards, and no HQ guards.
# Usage: python3 tests/test_wave_pecking.py <game folder> <port> [seed]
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
  for (let i=0;i<20*60*5;i++) update(0.05);
  const hq=hqOf(1); const mk=(type,role)=>{ const u=spawn(type,1,hq.x+(Math.random()-.5)*200,hq.y+(Math.random()-.5)*200); u.role=role; u.post=1; u.hill=0; return u; };
  for (const u of game.ents) if (u.team===1&&isCombat(u)&&!u.air&&u.type!=='engineer') u.hp=0;   // (a known army: clear what it has)
  update(0.05);
  const units={ outpost:[0,1,2,3].map(()=>mk('soldier','outpost')), hill:[0,1,2,3].map(()=>mk('rocket','hill')), guard:[0,1,2,3].map(()=>mk('soldier','guard')), hqguard:[0,1,2].map(()=>mk('soldier','hqguard')) };   // (outposts, hills and guards keep their jobs from tick to tick; garrisons and field guards need a real Derrick or raid)
  game.ai.waveSize=10; game.ai.nextWave=game.time; for (let k=0;k<5;k++) game.ai.known.set(90000+k,{x:myHq.x+k*10,y:myHq.y,type:'power'});   // (it knows of 5+ of your buildings: not an all-in)
  const before=game.ai.wavesSent||0; game.ai.timer=0;
  for (let i=0;i<20*3 && (game.ai.wavesSent||0)===before;i++){ update(0.05); }
  const inWave=r=>units[r].filter(u=>u.role==='wave').length;
  return JSON.stringify({ sent:(game.ai.wavesSent||0)-before, pulled: game.ai.peckPulled||0, outpost:inWave('outpost'), hill:inWave('hill'), guard:inWave('guard'), guardLeft: units.guard.filter(u=>u.role==='guard').length, hqguard:inWave('hqguard') }); })()"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.add_init_script("(()=>{ let a=SEED; Math.random=()=>{ a|=0; a=a+0x6D2B79F5|0; let t=Math.imul(a^a>>>15,1|a); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; })()".replace('SEED', sys.argv[3] if len(sys.argv) > 3 else '12345'))
    pg.goto(url); pg.evaluate("localStorage.clear(); localStorage.setItem('mini-rts-faction','ashen'); localStorage.setItem('mini-rts-map','huge'); localStorage.setItem('mini-rts-difficulty','hard')")
    pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    r = json.loads(pg.evaluate(JS)); print(r)
    check(r['sent'] == 1, 'with every unit on a job, the due wave still goes')
    check(r['outpost'] == 4 and r['hill'] == 4, 'taken first from outposts, then hills (%s of 4, %s of 4)' % (r['outpost'], r['hill']))
    check(r['guard'] == 2 and r['pulled'] == 10, 'then entrance guards, only as many as it needs for its 10 (%s guards, %s pulled)' % (r['guard'], r['pulled']))
    check(r['hqguard'] == 0 and r['guardLeft'] >= 2, 'HQ guards never go, at least 2 entrance guards stay (%s left)' % r['guardLeft'])
    check(not errs, 'no page errors %s' % errs[:2])
    pg.evaluate("localStorage.clear()"); b.close()
print('PASS' if ok else 'FAIL')
