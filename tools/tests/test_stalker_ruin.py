# v5.84: Stalkers train only at an old ruined Barracks in the jungle, captured by an Engineer and repaired to half (your call).
# Checks: your ordinary Barracks has no Stalker button and refuses one; the ruined Barracks on your half, once yours and repaired,
# trains them; a captured but unrepaired one doesn't; the Ashen computer goes for its own jungle Barracks and its Stalkers come from it.
# Usage: python3 tests/test_stalker_ruin.py <game folder> <port>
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
    def start(fac, diff='hard', mp='large'):
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-faction','{fac}'); localStorage.setItem('mini-rts-map','{mp}'); localStorage.setItem('mini-rts-difficulty','{diff}')")
        pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
        return pg, errs
    # you play the Ashen
    pg, errs = start('ashen')
    r = json.loads(pg.evaluate("""(()=>{ runAI = () => {}; for (const t of [0, 1]) { const st = game.ents.find(e => e.team === t && e.type === 'settler'); if (st) deploy(st); } for (let i = 0; i < 20 * 5; i++) update(0.05);
      const h = hqOf(0); game.credits[0] = 20000;
      const br = spawn('barracks', 0, h.x + 150, h.y); br.built = true; br.progress = 1;
      const pw = spawn('power', 0, h.x - 150, h.y); pw.built = true; pw.progress = 1;
      game.selected = new Set([br.id]); updateHUD();
      const btn = [...document.querySelectorAll('button')].find(x => x.dataset && x.dataset.unit === 'stalker');
      const shownPlain = !!btn && btn.style.display !== 'none' && btn.offsetParent !== null;
      const madePlain = produce(br, 'stalker');
      const mySide = e => (e.x - W / 2) * (h.x - W / 2) > 0;
      const ruin = game.ents.find(e => e.ruin && e.type === 'barracks' && mySide(e));
      ruin.team = 0;   // taken, still battered
      const madeBroken = produce(ruin, 'stalker');
      ruin.hp = ruin.maxHp * 0.6;   // repaired past half
      game.selected = new Set([ruin.id]); updateHUD();
      const shownRuin = !!btn && btn.style.display !== 'none';
      const madeRuin = produce(ruin, 'stalker');
      const soldierPlain = produce(br, 'soldier');
      return JSON.stringify({ shownPlain, madePlain, madeBroken, shownRuin, madeRuin, soldierPlain, ruinAt: [Math.round(ruin.x), Math.round(ruin.y)] }); })()"""))
    print(r)
    check(not r['shownPlain'] and not r['madePlain'], 'an ordinary Barracks shows no Stalker button and refuses to train one')
    check(r['soldierPlain'], 'it still trains Soldiers')
    check(not r['madeBroken'], 'a captured ruined Barracks below half health trains nothing')
    check(r['shownRuin'] and r['madeRuin'], 'the jungle Barracks, captured and repaired, has the Stalker button and trains one')
    check(not errs, 'no page errors %s' % errs[:2]); pg.close()
    # the Ashen computer
    for diff in ['hard', 'normal']:
        pg, errs = start('legion', diff)
        r = json.loads(pg.evaluate("""(()=>{ let took = null, works = null, first = null, fromRuin = true;
          const seen = new Set();
          for (let i = 0; i < 20 * 60 * 11; i++) { update(0.05);
            const rb = game.ents.find(e => e.ruin && e.type === 'barracks' && e.team === 1);
            if (rb && took === null) took = Math.round(game.time);
            if (rb && works === null && ruinWorks(rb)) works = Math.round(game.time);
            for (const e of game.ents) if (e.team === 1 && e.type === 'stalker' && !seen.has(e.id)) { seen.add(e.id); if (first === null) first = Math.round(game.time);
              const from = game.ents.filter(b => b.team === 1 && b.type === 'barracks').sort((a, b) => Math.hypot(a.x - e.x, a.y - e.y) - Math.hypot(b.x - e.x, b.y - e.y))[0]; if (!from || !from.ruin) fromRuin = false; } }
          return JSON.stringify({ took, works, first, stalkers: seen.size, fromRuin, posted: game.ents.filter(e => e.team === 1 && e.role === 'forest').length }); })()"""))
        print(diff, r)
        check(r['took'] is not None and r['works'] is not None, '%s: the Ashen computer takes its jungle Barracks (at %ss) and repairs it to half (at %ss)' % (diff, r['took'], r['works']))
        check(r['stalkers'] > 0 and r['fromRuin'], '%s: its Stalkers (%d, first at %ss) all come out of the jungle Barracks' % (diff, r['stalkers'], r['first']))
        check(not errs, '%s: no page errors %s' % (diff, errs[:2])); pg.close()
    b.close()
print('PASS' if ok else 'FAIL')
