# v5.78 fixes from your reports: (1) units rushing to defend a building fight enemies they meet on the way (they used to
# run past them to the one that raised the alarm, and die without shooting); (2) the computer's gates have open ground
# on both sides (no gate jammed against rock) and it keeps a clear lane in front of and behind them (no building in the
# way, turrets included); (3) walls no longer flicker in Spectator mode; (4) units stuck against an enemy wall or gate knock it
# down; (5) a unit sent to a spot inside a building stops beside it instead of walking into it.
# Usage: python3 tests/test_defend_gates.py <game folder> <port>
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
GATES = """(()=>{ const out=[]; for(const g of game.ents.filter(e=>e.type==='gate'&&e.team===T0)){
    const {hx,hy}=gateHalf(g.vertical); let blocked=0;
    for(let yy=g.y-hy+TC/2; yy<g.y+hy; yy+=TC) for(let xx=g.x-hx+TC/2; xx<g.x+hx; xx+=TC) for(const k of [1,2]) for(const sg of [-1,1]){ const px=g.vertical?xx+sg*k*TC:xx, py=g.vertical?yy:yy+sg*k*TC, t=terrainAt(px,py); if(!(t===T.GRASS||t===T.BRIDGE||t===T.FOREST)) blocked++; }
    const inLane=game.ents.filter(b=>b.team===T0&&isBuilding(b)&&!isWallType(b.type)&&(g.vertical?Math.abs(g.x-b.x)<halfX(b)+60&&Math.abs(g.y-b.y)<halfY(b)+GATE_HALF:Math.abs(g.y-b.y)<halfY(b)+60&&Math.abs(g.x-b.x)<halfX(b)+GATE_HALF)).map(b=>b.type);
    out.push({blocked, inLane}); } return JSON.stringify(out); })()"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    # 1. a defender meets an enemy on the way
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-faction','legion'); localStorage.setItem('mini-rts-difficulty','normal')"); pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn')
    r = json.loads(pg.evaluate("""(()=>{ runAI=()=>{}; for(const t of [0,1]) deploy(game.ents.find(e=>e.team===t&&e.type==='settler')); const U=n=>{for(let i=0;i<n;i++) update(0.05)}; U(5);
      for(const f of fog){f.vis.fill(1);f.exp.fill(1);}
      const h=hqOf(0); const x=h.x+420, y=h.y-260; const bar=spawn('barracks',0,x,y); bar.built=true; bar.progress=1; bar.hp=bar.maxHp=1e9;
      const A=spawn('rocket',1,x+120,y); A.hp=A.maxHp=1e6; A.passive=true; A.cooldown=1e9;
      const B=spawn('soldier',1,x-170,y+60); B.hp=B.maxHp=1e6; B.cooldown=0;   // in the way, shooting
      const d=spawn('soldier',0,x-330,y+60); d.hp=d.maxHp=1e6;
      let k=0; while(k<20*10){ bar.hitAt=game.time; bar.hitBy=A.id; A.order=null; A.x=x+120; A.y=y; B.order=null; B.x=x-170; B.y=y+60; for(const f of fog){f.vis.fill(1);} U(1); k++; }
      return JSON.stringify({bHurt:Math.round(1e6-B.hp), aHurt:Math.round(1e6-A.hp), order:d.order&&d.order.type, target:d.order&&d.order.target===B.id?'B':d.order&&d.order.target===A.id?'A':null}); })()"""))
    print(r)
    check(r['bHurt'] > 0, 'a defender rushing to a building under attack fights the enemy it meets on the way (it hit it for %d)' % r['bHurt'])
    check(not errs, 'no page errors %s' % errs[:3]); pg.close()
    # 2. the computer's gates: Hard on Large and on two random Huge maps
    for mp, seed in [('large', None), ('random', 186614), ('random', 960674)]:
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-map','{mp}'); localStorage.setItem('mini-rts-rsize','huge'); localStorage.setItem('mini-rts-seed','{seed or 1}'); localStorage.setItem('mini-rts-difficulty','hard'); localStorage.setItem('mini-rts-faction','legion')")
        pg.goto(url); pg.wait_for_timeout(1500); pg.click('#menuSkirmish'); pg.click('#ovBtn')
        pg.evaluate("""(()=>{ for(const t of [0,1]) deploy(game.ents.find(e=>e.team===t&&e.type==='settler')); const U=n=>{for(let i=0;i<n;i++) update(0.05)}; U(5); const h=hqOf(0); h.hp=h.maxHp=1e9;
          for(let i=0;i<20*600;i++) update(0.05); window.T0=1; })()""")
        gates = json.loads(pg.evaluate(GATES))
        print(mp, seed, gates)
        check(all(x['blocked'] == 0 for x in gates), '%s%s: every computer gate has open ground both sides (%d gates)' % (mp, ' #%s' % seed if seed else '', len(gates)))
        check(all(not x['inLane'] for x in gates), '%s%s: no computer building stands in a gate lane (%s)' % (mp, ' #%s' % seed if seed else '', [x['inLane'] for x in gates]))
        check(not errs, 'no page errors %s' % errs[:3]); pg.close()
    # 4. stuck at an enemy wall: knock it down; 5. a destination inside a building: stop beside it
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','normal')"); pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn')
    st = json.loads(pg.evaluate("""(()=>{ runAI=()=>{}; for(const t of [0,1]) deploy(game.ents.find(e=>e.team===t&&e.type==='settler')); const U=n=>{for(let i=0;i<n;i++) update(0.05)}; U(5);
      for(const f of fog){f.vis.fill(1);f.exp.fill(1);} const h=hqOf(0); const x=h.x+500, y=h.y-300;
      const t=spawn('light',0,x,y+60); t.hp=t.maxHp=1e6;
      const w=spawn('wall',1,x,y); w.hp=90; game.ents.filter(e=>e.type==='wall').length; bldDirty=true;
      t.order={type:'move', x:x, y:y-8}; t.prog={x:t.x,y:t.y,t:game.time-2}; t.blockN=2; t.nav={tx:x,ty:y-8,t:game.time,path:[{x:x,y:y-8}],i:0,fail:false,breaking:false};
      const sx=t.x, sy=t.y; let k=0, broke=false; while(k<20*12 && w.hp>0){ U(1); k++; if(t.order&&t.order.type==='attack'&&t.order.target===w.id) broke=true; if(!broke){ t.x=sx; t.y=sy; } }   // held in place: stuck against it
      const b2=spawn('barracks',0,x+300,y); b2.built=true; b2.progress=1; b2.hp=b2.maxHp; bldDirty=true; U(1);
      const s=spawn('soldier',0,x+300,y+200); s.order={type:'move',x:x+300,y:y}; let j=0, pushes=0; while(j<20*15 && s.order){ U(1); j++; }
      return JSON.stringify({wallDown:w.hp<=0, broke, secs:+(k/20).toFixed(1), soldierArrived:!s.order, gap:Math.round(edgeDist(s.x,s.y,b2)), secs2:+(j/20).toFixed(1)}); })()"""))
    print(st)
    check(st['broke'] and st['wallDown'], 'a tank stuck against an enemy wall turns its gun on it and knocks it down (%s s)' % st['secs'])
    check(st['soldierArrived'] and st['gap'] < 40, 'a unit sent to the middle of a building stops beside it (%d away, %s s) instead of walking into it' % (st['gap'], st['secs2']))
    check(not errs, 'no page errors %s' % errs[:3]); pg.close()
    # 3. walls in Spectator mode: drawn with the right sides every frame
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','hard')"); pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovSpectate')
    w = json.loads(pg.evaluate("""(()=>{ let frames=0, bad=0; for(let i=0;i<20*600;i++){ update(0.05); if(i<20*300) continue; const ws=game.ents.filter(e=>e.type==='wall'); if(!ws.length) continue; frames++;
      if(ws.some(w=>wallTeam[Math.floor(w.y/TC)*TCOLS+Math.floor(w.x/TC)]!==w.team)) bad++; } return JSON.stringify({frames, bad}); })()"""))
    print(w)
    check(w['frames'] > 0 and w['bad'] == 0, 'Spectator mode: walls drawn right in every frame (%d wrong of %d)' % (w['bad'], w['frames']))
    check(not errs, 'no page errors %s' % errs[:3]); pg.close()
    b.close()
print('PASS' if ok else 'FAIL')
