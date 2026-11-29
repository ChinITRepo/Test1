# v5.78: a computer unit nearly dead (under 35%) with its Medbay close by goes to heal even in the middle of a fight
# (your report: a tank close to death right beside a Medbay kept fighting). Checked for a tank and a soldier, on both
# sides of a spectated game (so the blue computer does it too). A unit only lightly hurt keeps fighting.
# Usage: python3 tests/test_medbay_retreat.py <game folder> <port>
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
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','hard'); localStorage.setItem('mini-rts-faction','legion')"); pg.goto(url); pg.wait_for_timeout(1000)
    pg.click('#menuSkirmish'); pg.click('#ovSpectate')
    r = json.loads(pg.evaluate("""(()=>{ const U=n=>{for(let i=0;i<n;i++) update(0.05)}; U(20*3);
      const out=[];
      for(const team of [1,0]) for(const [type,hp] of [['light',0.2],['soldier',0.25],['light',0.8]]){
        const hq=hqOf(team); const med=spawn('medbay',team,hq.x+(team?-1:1)*150,hq.y+150); med.built=true; bldDirty=true;
        const foeT=1-team, u=spawn(type,team,med.x+(team?-1:1)*170,med.y), foe=spawn('soldier',foeT,u.x+(team?-1:1)*90,u.y);
        foe.hp=foe.maxHp=1e6; foe.passive=true; foe.order={type:'move',x:foe.x,y:foe.y};
        u.hp=u.maxHp*hp; u.order={type:'attack',target:foe.id};
        let went=false; for(let k=0;k<20*8;k++){ u.hp=u.maxHp*hp; U(1); foe.x=u.x+(team?-1:1)*90; foe.y=u.y; if(u.role==='heal' && Math.hypot(u.x-med.x,u.y-med.y)<Math.hypot(foe.x-med.x,foe.y-med.y)) { went=true; } }
        const dist=Math.round(edgeDist(u.x,u.y,med));
        out.push({team,type,hp,role:u.role,went,dist});
        u.hp=0; foe.hp=0; med.hp=0; U(2);
      }
      return JSON.stringify(out); })()"""))
    for x in r: print(x)
    for x in r:
        side = 'red' if x['team'] == 1 else 'blue'
        if x['hp'] < 0.35: check(x.get('role') == 'heal' and x['dist'] < 60, '%s %s at %d%% leaves the fight for the Medbay (role %s, %d from it)' % (side, x['type'], x['hp']*100, x.get('role'), x['dist']))
        else: check(x.get('role') != 'heal', '%s %s at %d%% keeps fighting (role %s)' % (side, x['type'], x['hp']*100, x.get('role')))
    check(not errs, 'no page errors %s' % errs[:3])
    b.close()
print('PASS' if ok else 'FAIL')
