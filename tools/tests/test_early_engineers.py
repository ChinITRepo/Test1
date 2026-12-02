# v5.96 (your call, 'cap early engineers'): the computer trains no more than 4 Engineers in the first 6 minutes,
# 3 for buildings (captures and turrets) and 1 for repairs, including any it loses.
# In your Random Huge #908336 game the Ashen made 9 early, for ruins and Oil Derricks, and fell behind on Extractors.
# Here every computer Engineer is killed as soon as it appears, so it keeps wanting new ones; it should stop at 4 until 6:00.
# Usage: python3 tests/test_early_engineers.py <game folder> <port> [seed]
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
  const seen=new Set(); let before6=0, after6=0, firstAfter=null;
  for (let i=0;i<20*60*8;i++){ update(0.05); if (i%10) continue;
    for (const e of game.ents) if (e.team===1&&e.type==='engineer'&&!seen.has(e.id)){ seen.add(e.id); if (game.time<360) before6++; else { after6++; if (firstAfter===null) firstAfter=Math.round(game.time); } e.hp=0; } }
  return JSON.stringify({ b: game.ai.engMadeB||0, r: game.ai.engMadeR||0, before6, after6, firstAfter, faction: factionOf(1), over: !!game.over, t: Math.round(game.time) }); })()"""
JS2 = r"""(()=>{ for (let i=0;i<20*12;i++) update(0.05); const st=game.ents.find(e=>e.team===0&&e.type==='settler'); if (st) deploy(st); for (let i=0;i<20*4;i++) update(0.05); const myHq=hqOf(0); if (myHq) myHq.hp=myHq.maxHp=1e9;
  // its Engineers are killed until it has trained its 3 for buildings; then one of its buildings is damaged and Engineers are left alone
  for (let i=0;i<20*60*3;i++){ update(0.05); for (const e of game.ents) if (e.team===1&&e.type==='engineer') e.hp=0; }
  const hurt=game.ents.find(e=>e.team===1&&e.type==='power'&&e.built)||game.ents.find(e=>e.team===1&&isBuilding(e)&&e.built&&!isWallType(e.type)); hurt.hp=hurt.maxHp*0.4;
  for (let i=0;i<20*60*2.5;i++){ update(0.05); if (game.time>355) break; if (hurt.hp<hurt.maxHp*0.4) hurt.hp=hurt.maxHp*0.4; }
  return JSON.stringify({ t: Math.round(game.time), b: game.ai.engMadeB||0, r: game.ai.engMadeR||0, hurt: hurt.type }); })()"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.add_init_script("(()=>{ let a=SEED; Math.random=()=>{ a|=0; a=a+0x6D2B79F5|0; let t=Math.imul(a^a>>>15,1|a); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; })()".replace('SEED', sys.argv[3] if len(sys.argv) > 3 else '12345'))
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-faction','legion'); localStorage.setItem('mini-rts-map','huge'); localStorage.setItem('mini-rts-difficulty','hard'); localStorage.removeItem('mini-rts-campaign')")
    pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    r = json.loads(pg.evaluate(JS)); print(r)
    check(r['faction'] == 'ashen', 'the computer plays the Ashen')
    check(1 <= r['before6'] <= 4, 'no more than 4 Engineers trained before 6:00, though each was lost at once (%s)' % r['before6'])
    check(r['after6'] >= 1, 'after 6:00 it trains them again (%s, first at %s s)' % (r['after6'], r['firstAfter']))
    pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    r2 = json.loads(pg.evaluate(JS2)); print(r2)
    check(r2['b'] <= 3 and r2['r'] == 1, 'with a damaged %s and its 3 building Engineers used up, it still trains 1 for repairs, and no more, before 6:00 (%s for buildings, %s for repairs)' % (r2['hurt'], r2['b'], r2['r']))
    check(not errs, 'no page errors %s' % errs[:2])
    b.close()
print('PASS' if ok else 'FAIL')
