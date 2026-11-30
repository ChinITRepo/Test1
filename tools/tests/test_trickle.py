# v5.86: money trickles (your call). Oil Derricks pay the same $100 per 15 s, $1 at a time; buildings, turrets and units cost
# nothing up front and drain their price as they go up / train, waiting at $0; selling gives back half of what's been paid;
# the computer never goes into debt. Usage: python3 tests/test_trickle.py <game folder> <port>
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
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url); pg.evaluate("localStorage.setItem('mini-rts-faction','legion'); localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','easy')")
    pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    r = json.loads(pg.evaluate("""(()=>{ runAI = () => {}; for (const t of [0, 1]) { const st = game.ents.find(e => e.team === t && e.type === 'settler'); if (st) deploy(st); }
      for (let i = 0; i < 100; i++) update(0.05);
      const U = () => { update(0.05); game.credits[0] -= INCOME * 0.05; };   // (the trickle income taken back out while measuring)
      const out = {}, h = hqOf(0);
      // a Derrick of yours: $1 at a time
      const d = game.ents.find(e => e.type === 'derrick'); d.team = 0; d.payT = 0; d.owe = 0;
      game.credits[0] = 0; let biggest = 0, last = 0;
      for (let i = 0; i < 20 * 30; i++) { U(); const c = game.credits[0]; biggest = Math.max(biggest, c - last); last = c; }
      out.derrick30 = Math.round(game.credits[0]); out.derrickStep = biggest; d.team = NEUTRAL;
      // a Barracks: nothing up front, drained as it goes up
      game.credits[0] = 1000;
      let spot = null; for (let a = 0; a < 6.28 && !spot; a += 0.3) for (const r of [170, 220, 260]) { const x = h.x + Math.cos(a) * r, y = h.y + Math.sin(a) * r; if (canPlace(0, 'barracks', x, y)) { spot = { x, y }; break; } }
      placeBuilding(0, 'barracks', spot.x, spot.y);
      const br = game.ents.find(e => e.team === 0 && e.type === 'barracks');
      out.afterPlace = Math.round(game.credits[0]);
      const bt = STATS.barracks.buildTime * slowOf(br);
      for (let i = 0; i < Math.round(20 * bt / 2); i++) U();
      out.halfway = Math.round(game.credits[0]); out.halfProg = +br.progress.toFixed(2);
      for (let i = 0; i < Math.round(20 * bt); i++) U();
      out.done = Math.round(game.credits[0]); out.built = br.built;
      // out of money: a Refinery with $100 stops at about a fifth, then carries on when money comes
      game.credits[0] = 100;
      let s2 = null; for (let a = 0; a < 6.28 && !s2; a += 0.3) for (const r of [180, 230, 280]) { const x = h.x + Math.cos(a) * r, y = h.y + Math.sin(a) * r; if (canPlace(0, 'refinery', x, y)) { s2 = { x, y }; break; } }
      placeBuilding(0, 'refinery', s2.x, s2.y);
      const rf = game.ents.find(e => e.team === 0 && e.type === 'refinery');
      for (let i = 0; i < 20 * 40; i++) U();
      out.stuckProg = +rf.progress.toFixed(3); out.stuckCash = +game.credits[0].toFixed(2);
      out.sellStuck = sellValue(rf);
      game.credits[0] = 1000; for (let i = 0; i < 20 * 40; i++) U();
      out.rfBuilt = rf.built; out.rfCash = Math.round(game.credits[0]);
      // training: a Soldier with $50 gets half way and waits
      game.credits[0] = 50; produce(br, 'soldier');
      for (let i = 0; i < 20 * 20; i++) U();
      out.trainPart = +(br.trainT / (TRAIN_TIME.soldier * slowOf(br))).toFixed(2); out.trainCash = +game.credits[0].toFixed(2); out.sellQ = Math.floor(br.qPaid || 0);
      game.credits[0] = 100; const n0 = game.ents.filter(e => e.team === 0 && e.type === 'soldier').length;
      for (let i = 0; i < 20 * 10; i++) U();
      out.trained = game.ents.filter(e => e.team === 0 && e.type === 'soldier').length - n0; out.trainCash2 = Math.round(game.credits[0]);
      return JSON.stringify(out); })()"""))
    print(r)
    check(abs(r['derrick30'] - 200) <= 2 and r['derrickStep'] <= 1.01, 'a Derrick pays $1 at a time: $%d in 30 s (the same $100 per 15 s), never more than $%.2f at once' % (r['derrick30'], r['derrickStep']))
    check(r['afterPlace'] == 1000, 'placing a Barracks takes nothing up front ($%d left of $1,000)' % r['afterPlace'])
    check(abs(r['halfway'] - (1000 - 300 * r['halfProg'])) <= 3, 'half way up it has cost about half its price ($%d left at %d%%)' % (r['halfway'], r['halfProg'] * 100))
    check(r['built'] and r['done'] == 700, 'finished, it has cost exactly $300 ($%d left)' % r['done'])
    check(0.18 <= r['stuckProg'] <= 0.22 and r['stuckCash'] < 1, 'a Refinery started with $100 stops at about a fifth (%d%%) with the money gone ($%.2f)' % (r['stuckProg'] * 100, r['stuckCash']))
    check(r['sellStuck'] == 50, 'selling it then gives back half of what was paid ($%d of $100)' % r['sellStuck'])
    check(r['rfBuilt'] and r['rfCash'] == 600, 'with money again it carries on and finishes ($%d left of $1,000: the other $400)' % r['rfCash'])
    check(0.45 <= r['trainPart'] <= 0.55 and r['trainCash'] < 1, 'a $100 Soldier started with $50 trains half way and waits (%d%%)' % (r['trainPart'] * 100))
    check(r['sellQ'] == 50 or r['sellQ'] == 49, 'what was paid toward it ($%d) would come back if the Barracks were sold' % r['sellQ'])
    check(r['trained'] == 1 and r['trainCash2'] == 50, 'with money it finishes for the other $50 ($%d left of $100)' % r['trainCash2'])
    check(not errs, 'no page errors %s' % errs[:3]); pg.close()
    # the computer: never in debt, and it still builds and trains
    for diff in ['hard', 'normal']:
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-faction','legion'); localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','{diff}')")
        pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovSpectate')
        r = json.loads(pg.evaluate("""(()=>{ let low = 1e9, lowOwed = 1e9;
          for (let i = 0; i < 20 * 60 * 10; i++) { update(0.05); low = Math.min(low, game.credits[1], game.credits[0]); if (i % 20 === 0) lowOwed = Math.min(lowOwed, game.credits[1] - owedBy(1)); }
          const st = game.stats; return JSON.stringify({ low: +low.toFixed(2), lowOwed: Math.round(lowOwed), red: { b: st[1].buildings, u: st[1].units, spent: Math.round(st[1].spent) }, blue: { b: st[0].buildings, u: st[0].units, spent: Math.round(st[0].spent) } }); })()"""))
        print(diff, r)
        check(r['low'] >= -0.01, '%s spectate, 10 min: neither computer goes below $0 (lowest $%.2f)' % (diff, r['low']))
        check(r['red']['b'] >= 10 and r['red']['u'] >= 20 and r['blue']['b'] >= 10, '%s: both still build and train (red %d buildings, %d units; blue %d buildings)' % (diff, r['red']['b'], r['red']['u'], r['blue']['b']))
        check(not errs, '%s: no page errors %s' % (diff, errs[:3])); pg.close()
    b.close()
print('PASS' if ok else 'FAIL')
