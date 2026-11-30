# v5.87: Legion 3 "Into the Hills" (your design, your drawing turned on its side). Checks: the briefing and map; your Settler
# with 5 Soldiers and 5 Grenadiers driving in at the bottom right, $1,500; the Ashen walled base (gap for the road), garrison,
# Cannon Turrets and Stalkers deep in the forests; deploying ticks the first objective; a lost garrison unit is replaced
# from the Barracks and walks to its post; hitting the base brings the garrison; destroying everything wins; losing your
# HQ and Settler loses. Usage: python3 tests/test_legion3.py <game folder> <port>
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
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    def start():
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-campaign','legion3')"); pg.goto(url); pg.wait_for_timeout(1100)
        brief = pg.evaluate("ui.ovTitle.textContent")
        pg.click('#ovBtn'); pg.wait_for_timeout(200)
        pg.evaluate("window.U=n=>{for(let i=0;i<n;i++) update(0.05)}")
        return pg, errs, brief
    pg, errs, brief = start()
    check('Into the Hills' in brief, 'the briefing: %s' % brief)
    r = json.loads(pg.evaluate("""(()=>{ U(20*12); const mine=game.ents.filter(e=>e.team===0); const st=mine.find(e=>e.type==='settler');
      const theirs=game.ents.filter(e=>e.team===1&&!isWallType(e.type)); const walls=game.ents.filter(e=>e.team===1&&isWallType(e.type));
      const gapOpen = !walls.some(w=>w.y>300&&w.y<540);
      const stalkers=theirs.filter(e=>e.type==='stalker').map(s=>terrainAt(s.x,s.y)===T.FOREST);
      return JSON.stringify({ map: mapChoice, cash: Math.round(game.credits[0]), units: mine.filter(e=>isUnit(e)).map(e=>e.type).sort(), settlerAt: st&&[Math.round(st.x),Math.round(st.y)],
        start: [START[0].x, START[0].y], walls: walls.length, gapOpen, b: theirs.filter(isBuilding).map(e=>e.type).sort(), army: theirs.filter(e=>isCombat(e)).length, stalkers }); })()"""))
    print(r)
    check(r['map'] == 'legion3' and r['cash'] == 1500, 'its own map, $1,500')
    check(r['units'].count('soldier') == 5 and r['units'].count('grenadier') == 5 and 'settler' in r['units'], 'a Settler, 5 Soldiers and 5 Grenadiers')
    check(r['settlerAt'] and abs(r['settlerAt'][0] - r['start'][0]) < 120 and abs(r['settlerAt'][1] - r['start'][1]) < 120, 'the Settler drives in from the bottom-right corner to the start (%s)' % r['settlerAt'])
    check(r['walls'] >= 15 and r['gapOpen'], 'the Ashen wall (%d pieces) with the gap for the road' % r['walls'])
    check(set(['hq', 'barracks', 'factory', 'refinery', 'cannon']).issubset(set(r['b'])) and r['b'].count('cannon') == 2, 'the Ashen base: %s' % r['b'])
    check(r['army'] >= 20 and len(r['stalkers']) == 4 and all(r['stalkers']), 'their garrison (%d) and 4 Stalkers in the forests' % r['army'])
    r = json.loads(pg.evaluate("""(()=>{ const st=game.ents.find(e=>e.team===0&&e.type==='settler'); deploy(st); U(20*3);
      const set=game.mission.obj.find(o=>o.id==='set').done;
      // kill a garrison Soldier: one should come out of the Barracks and walk to its post
      const post=game.mission.posts.find(p=>p.type==='soldier'); const u=byId(post.id); u.hp=0; U(20);
      const t0=game.time; let back=null; for(let i=0;i<20*60&&!back;i++){ U(1); const n=byId(post.id); if(n&&n.hp>0&&n.id!==u.id&&Math.hypot(n.x-post.x,n.y-post.y)<60) back=Math.round(game.time-t0); }
      return JSON.stringify({ set, back }); })()"""))
    print(r)
    check(r['set'], 'deploying the Settler ticks "Set up your base"')
    check(r['back'] is not None, 'a lost garrison Soldier is replaced and the new one reaches its post (%s s)' % r['back'])
    r = json.loads(pg.evaluate("""(()=>{ const hq=game.ents.find(e=>e.team===1&&e.type==='hq'); const me=spawn('light',0,hq.x-120,hq.y+60); me.hp=me.maxHp=1e9; me.passive=true;
      hq.hitBy=me.id; hq.hitAt=game.time; U(10); const coming=game.mission.posts.filter(p=>{const u=byId(p.id); return u&&u.order&&u.order.type==='attack'&&u.order.target===me.id;}).length; me.hp=0; U(2);
      return JSON.stringify({ coming }); })()"""))
    print(r)
    check(r['coming'] >= 10, 'hitting the base brings the garrison (%d go for the attacker)' % r['coming'])
    r = json.loads(pg.evaluate("""(()=>{ for(const e of game.ents) if(e.team===1&&!isWallType(e.type)) e.hp=0; U(20*3);
      return JSON.stringify({ over: game.over, title: ui.ovTitle.textContent }); })()"""))
    check(r['over'] == 'win' and r['title'] == 'Mission complete', 'destroying every Ashen unit and building (walls aside) wins: %s' % r)
    check(not errs, 'no page errors %s' % errs[:3]); pg.close()
    pg, errs, _ = start()
    r = json.loads(pg.evaluate("""(()=>{ U(20*5); for(const e of game.ents) if(e.team===0&&(e.type==='settler'||e.type==='hq')) e.hp=0; U(20*7); return JSON.stringify({ over: game.over, title: ui.ovTitle.textContent }); })()"""))
    check(r['over'] == 'lose', 'losing your HQ and Settler fails it: %s' % r)
    check(not errs, 'no page errors %s' % errs[:3])
    b.close()
print('PASS' if ok else 'FAIL')
