# Spectated batch (v5.79): Legion vs Ashen computer games on Huge, Hard, each to a win or the minute limit, one JSON report line per game (the game report plus tech times and strikes). Usage: python3 batch.py <game folder> <port> <out.jsonl> '<json list of [seed, faction]>' [max minutes]
import sys, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), functools.partial(Q, directory=sys.argv[1]))
threading.Thread(target=srv.serve_forever, daemon=True).start()
games = json.loads(sys.argv[4]); mins = float(sys.argv[5]) if len(sys.argv) > 5 else 40
JS = """((mins)=>{ const KEYS=['tech','reactor','satellite','laser','missile','veil','heavy','bulwark','sam','helipad'];
  const first=[{},{}], strikes=[[],[]], lastN=[null,null], veils={};
  for(let i=0;i<20*60*mins && !game.over;i++){ update(0.05);
    for(const t of [0,1]){ const n=game.napalmAt[t]; if(n!==lastN[t]){ if(n!==null) strikes[t].push(Math.round(game.time)); lastN[t]=n; } }
    if(i%20) continue;
    for(const e of game.ents){ if(e.team>1) continue; if(e.type==='veil') veils[e.id]=e.team;
      if(!KEYS.includes(e.type)) continue; if(isBuilding(e)&&!e.built) continue; if(first[e.team][e.type]===undefined) first[e.team][e.type]=Math.round(game.time); } }
  const r=buildReport(); delete r.timeline;
  r.first=first; r.strikes=strikes; r.over=game.over; r.secs=Math.round(game.time);
  return JSON.stringify(r); })(MINS)""".replace('MINS', str(mins))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for seed, fac in games:
        pg = b.new_page(); url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-map','random'); localStorage.setItem('mini-rts-rsize','huge'); localStorage.setItem('mini-rts-seed','{seed}'); localStorage.setItem('mini-rts-difficulty','hard'); localStorage.setItem('mini-rts-faction','{fac}')")
        pg.goto(url); pg.wait_for_timeout(1500); pg.click('#menuSkirmish'); pg.click('#ovSpectate')
        try:
            r = json.loads(pg.evaluate(JS)); r['seed'] = seed
        except Exception as ex:
            r = {'seed': seed, 'error': str(ex)[:300]}
        with open(sys.argv[3], 'a') as f: f.write(json.dumps(r) + '\n')
        pg.close()
    b.close()
