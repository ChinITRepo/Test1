# Not a test: spectates computer-vs-computer games and prints when each side first has each building and unit (Reactor, Satellite Radar,
# Laser and Missile Turrets, Veil, Heavy Tank...), when it calls its Napalm Strike or Orbital Barrage, its money each minute and waves sent.
# Usage: python3 tools/watch_tech.py <game folder> <port> '[["random","huge",995592,"hard"]]' [minutes, default 20]
# v5.79 (after the fix): on Hard every side had its Satellite Radar by 11-14 min and struck within a minute; Normal by 17-18 min.
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
games = json.loads(sys.argv[3]); mins = float(sys.argv[4]) if len(sys.argv)>4 else 20
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for mp, size, seed, diff in games:
        pg = b.new_page(); url=f'http://127.0.0.1:{sys.argv[2]}/index.html'
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-map','{mp}'); localStorage.setItem('mini-rts-rsize','{size}'); localStorage.setItem('mini-rts-seed','{seed}'); localStorage.setItem('mini-rts-difficulty','{diff}'); localStorage.setItem('mini-rts-faction','legion')")
        pg.goto(url); pg.wait_for_timeout(1500); pg.click('#menuSkirmish'); pg.click('#ovSpectate')
        r = pg.evaluate("""((mins)=>{ const KEYS=['factory','tech','reactor','satellite','radar','missile','laser','sam','cannon','mg','helipad','heavy','veil','mrl','flametank','bulwark','stalker','sniper','heli','bike','light','artillery'];
          const first=[{},{}], strikes=[[],[]], lastN=[null,null], cashLog=[[],[]], waves=[];
          for(let i=0;i<20*60*mins && !game.over;i++){ update(0.05); for(const t of [0,1]){ const n=game.napalmAt[t]; if(n!==lastN[t]){ if(n!==null) strikes[t].push(Math.round(game.time)); lastN[t]=n; } } if(i%20) continue;
            for(const e of game.ents){ if(e.team>1||!KEYS.includes(e.type)) continue; if(isBuilding(e)&&!e.built) continue; if(first[e.team][e.type]===undefined) first[e.team][e.type]=Math.round(game.time); }
            if(i%1200===0){ for(const t of [0,1]) cashLog[t].push(Math.round(game.credits[t])); waves.push([game.ai0&&game.ai0.wavesSent||0, game.ai&&game.ai.wavesSent||0]); } }
          const fmt=s=>s===undefined?'-':Math.floor(s/60)+':'+String(s%60).padStart(2,'0');
          const out={secs:Math.round(game.time), over:game.over, factions:game.factions};
          for(const t of [0,1]) out['t'+t]=Object.fromEntries(KEYS.filter(k=>first[t][k]!==undefined).map(k=>[k,fmt(first[t][k])]));
          out.strikes=strikes.map(a=>a.map(fmt)); out.cash=cashLog; out.waves=waves;
          out.earned=game.stats?game.stats.map(s=>s&&s.earned):null;
          return JSON.stringify(out); })(MINS)""".replace("MINS", str(mins)))
        print(mp, size, seed, diff, r, flush=True)
        pg.close()
    b.close()
