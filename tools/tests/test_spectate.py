# v5.77: Spectator mode. The Skirmish screen has a Spectate button: two computers fight while you watch the whole map
# (neither computer sees more than usual), the build panel is hidden, taps do nothing, a Speed button runs it at 1x/2x/4x,
# the money chip shows both sides, and the end screen names the winning faction.
# Usage: python3 tests/test_spectate.py <game folder> <port> [picture folder]
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
pics = sys.argv[3] if len(sys.argv) > 3 else None
ok = True
def check(cond, msg):
    global ok
    print(('  ok   ' if cond else '  FAIL ') + msg); ok = ok and cond
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 900, 'height': 600}, device_scale_factor=2); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','normal'); localStorage.setItem('mini-rts-faction','legion'); localStorage.removeItem('mini-rts-campaign'); localStorage.removeItem('mini-rts-sandbox')")
    pg.goto(url); pg.wait_for_timeout(1200)
    pg.click('#menuSkirmish'); pg.wait_for_timeout(100)
    check(pg.is_visible('#ovSpectate'), 'the Skirmish screen has a Spectate button')
    pg.click('#ovSpectate'); pg.wait_for_timeout(300)
    s = json.loads(pg.evaluate("JSON.stringify({spectate:game.spectate, panel:document.getElementById('panel').style.display, speed:document.getElementById('btnSpeed').offsetParent!==null, factions:game.factions, landing:!!game.landing})"))
    print(s)
    check(s['spectate'] and s['panel'] == 'none' and s['speed'] and s['factions'] == ['legion', 'ashen'] and not s['landing'], 'it starts a spectated game: Legion vs Ashen, build panel hidden, Speed button shown')
    pg.click('#btnSpeed'); sp = pg.evaluate("[specSpeed, document.getElementById('btnSpeed').textContent]"); pg.click('#btnSpeed'); pg.click('#btnSpeed')
    check(sp == [2, 'Speed 2×'], 'the Speed button steps through 1x, 2x, 4x (%s)' % sp)
    r = json.loads(pg.evaluate("""(()=>{ const U=n=>{ for(let i=0;i<n;i++) update(0.05); };
      const seen0=()=>fog[0].vis.reduce((a,v)=>a+v,0); U(20*5);
      const sideOf=t=>[...new Set(game.ents.filter(e=>e.team===t&&isBuilding(e)).map(e=>e.type))].sort();
      let k=0, at={}; while(k<20*900 && !game.over){ U(20); k+=20; if(k===20*240){ at.b0=sideOf(0); at.b1=sideOf(1); at.fog0=seen0(); at.total=fog[0].vis.length; } }
      const tap=game.ents.find(e=>e.team===0&&isUnit(e)); if(tap){ game.selected=new Set(); handleTap(tap.x,tap.y); }
      return JSON.stringify({at, over:game.over, secs:Math.round(game.time), made:game.track.made, lost:[game.stats[0].unitsLost, game.stats[1].unitsLost], waves:[game.ai.wavesSent||0, (game.ai0||{}).wavesSent||0],
        title:ui.ovTitle.textContent, chip:document.getElementById('credits').textContent, tapSelected:game.selected.size,
        teamsOk:game.ents.every(e=>e.team===0||e.team===1||e.team===NEUTRAL), report:(()=>{ const rp=buildReport(); return {spectated:rp.spectated, keys:Object.keys(rp.stats), factions:rp.factions, result:rp.result, header:document.getElementById('results').textContent.slice(0,80)}; })()}); })()"""))
    print(json.dumps(r)[:1500])
    a = r['at']
    check(all(t in a['b0'] for t in ['hq', 'barracks', 'refinery', 'factory']) and all(t in a['b1'] for t in ['hq', 'barracks', 'refinery', 'factory']), 'by 4 minutes both computers have built up: blue %s, red %s' % (a['b0'], a['b1']))
    check(sum(r['made']['you'].values() if isinstance(r['made'], dict) else r['made'][0].values()) >= 20 if False else sum(r['made'][0].values()) >= 20 and sum(r['made'][1].values()) >= 20, 'both make an army: %d and %d units' % (sum(r['made'][0].values()), sum(r['made'][1].values())))
    check(r['waves'][0] >= 1 and r['waves'][1] >= 1 and r['lost'][0] > 0 and r['lost'][1] > 0, 'both attack: waves %s, units lost %s' % (r['waves'], r['lost']))
    check(a['fog0'] < a['total'] * 0.9, "blue's own fog isn't lifted by your view: it sees %d of %d squares at 4 minutes" % (a['fog0'], a['total']))
    check(r['teamsOk'] and r['tapSelected'] == 0, 'sides stay right after the swaps, and taps select nothing')
    rp = r['report']; print(rp)
    check(rp['spectated'] and rp['keys'] == ['blue', 'red'] and rp['factions'] == {'blue': 'legion', 'red': 'ashen'}, 'the game report says blue and red (with their factions), not you and enemy: %s, result %s' % (rp['keys'], rp['result']))
    check('Legion' in r['chip'] and 'Ashen' in r['chip'], "the money chip shows both sides: '%s'" % r['chip'])
    if r['over']:
        check(r['title'] in ('The Legion wins!', 'The Ashen wins!'), 'the end screen names the winner: %s (after %d s)' % (r['title'], r['secs']))
    else:
        print('  (no winner within 15 minutes: %d s)' % r['secs'])
    if pics:
        pg.goto(url); pg.wait_for_timeout(1200); pg.click('#menuSkirmish'); pg.click('#ovSpectate')
        pg.evaluate("""(()=>{ for(let i=0;i<20*330;i++) update(0.05); const u=game.ents.filter(e=>isCombat(e)&&e.hp>0); let best=null,bn=0; for(const a of u){ const n=u.filter(o=>o.team!==a.team&&Math.hypot(o.x-a.x,o.y-a.y)<250).length; if(n>bn){bn=n;best=a;} }
          const c=best||hqOf(0); cam.x=c.x; cam.y=c.y; setZoom(1.1); clampCam(); game.paused=false; })()""")
        pg.wait_for_timeout(600); pg.screenshot(path=f'{pics}/spectate.png')
    check(not errs, 'no page errors %s' % errs[:3])
    b.close()
print('PASS' if ok else 'FAIL')
