# v5.88 (your call): a computer with no Extractors and no money sells buildings to buy an Extractor (or a Refinery, which brings one);
# with several Refineries it sells a Refinery first; while it restarts its other building and training waits; it doesn't sell when
# it can still afford one, and never at the start of a game.
# Usage: python3 tests/test_restart_economy.py <game folder> <port>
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
SETUP = """(()=>{ for (let i = 0; i < 20 * 60 * 5; i++) update(0.05);   // 5 minutes of the computer building up
  window.__info = { at5: game.ents.filter(e => e.team === 1 && isBuilding(e) && !isWallType(e.type)).map(e => e.type).join(','), soldOpening: game.ents.some(e => e.sold && e.team === 1) };
})()"""
RUN = """((kill, money, secs) => { const ai = game.ai;
  const sold = []; const orig = sellBuilding;
  sellBuilding = b => { if (b.team === 1) sold.push(b.type); return orig(b); };
  for (const e of game.ents) if (e.team === 1 && (e.type === 'extractor' || (kill === 'refineries' && e.type === 'refinery'))) e.hp = 0;
  update(0.05); game.credits[1] = money;
  const br = game.ents.find(e => e.team === 1 && e.type === 'barracks' && e.built && !e.ruin); if (br) produce(br, 'soldier');   // (something in training, to see it wait)
  const before = game.ents.filter(e => e.team === 1 && isBuilding(e) && !isWallType(e.type)).map(e => e.type);
  const refsBefore = before.filter(t => t === 'refinery').length;
  let held = false, xAt = null, holdLeft = null;
  for (let i = 0; i < 20 * secs; i++) { update(0.05);
    if (game.ents.some(e => e.team === 1 && e.hold)) held = true;
    if (xAt === null && game.ents.some(e => e.team === 1 && e.type === 'extractor')) xAt = Math.round(i / 20);
    if (xAt !== null && i > (xAt + 2) * 20) { holdLeft = game.ents.some(e => e.team === 1 && e.hold); break; }
  }
  sellBuilding = orig;
  return JSON.stringify({ before: before.join(','), refsBefore, sold, firstSold: sold[0] || null, held, xAt, holdLeft, restart: !!ai.restart, money: Math.round(game.credits[1]) });
})"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    def start(diff='hard', fac='legion'):
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.evaluate(f"localStorage.setItem('mini-rts-faction','{fac}'); localStorage.setItem('mini-rts-map','large'); localStorage.setItem('mini-rts-difficulty','{diff}')")
        pg.goto(url); pg.wait_for_timeout(1000); pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
        pg.evaluate(SETUP)
        return pg, errs
    # 1: Extractors gone, several Refineries, no money: a Refinery sold first, then an Extractor bought
    pg, errs = start('hard')
    info = pg.evaluate("window.__info"); print(info)
    check(not info['soldOpening'], 'nothing sold in the first 5 minutes of an ordinary game')
    r = json.loads(pg.evaluate(RUN + "('extractors', 0, 120)")); print(r)
    check(r['refsBefore'] >= 2, 'it had %d Refineries' % r['refsBefore'])
    check(r['firstSold'] == 'refinery', 'with several Refineries and no Extractors, a Refinery is sold first (%s)' % r['sold'])
    check(r['held'], 'its other building and training waited while it restarted')
    check(r['xAt'] is not None and r['xAt'] <= 20, 'an Extractor out within 20 s (%ss)' % r['xAt'])
    check(r['xAt'] is not None, 'an Extractor out after %ss' % r['xAt'])
    check(r['holdLeft'] is False and not r['restart'], 'the holds are lifted once it has an Extractor')
    check(not errs, 'no page errors %s' % errs[:2]); pg.close()
    # 2: Extractors and Refineries gone, no money: sells, puts down a Refinery, which brings its Extractor
    pg, errs = start('normal', 'ashen')
    r = json.loads(pg.evaluate(RUN + "('refineries', 0, 150)")); print(r)
    check(len(r['sold']) >= 1 and 'refinery' not in r['sold'] and ('factory' not in r['sold'] or 'barracks' in r['sold']), 'no Refinery left: sold %s (its last War Factory only after its last Barracks)' % r['sold'])
    check(r['xAt'] is not None, 'a new Refinery went up and its Extractor came out after %ss' % r['xAt'])
    check(not errs, 'no page errors %s' % errs[:2]); pg.close()
    # 3: Extractors gone but money enough: nothing sold
    pg, errs = start('hard')
    r = json.loads(pg.evaluate(RUN + "('extractors', 2000, 60)")); print(r)
    check(not r['sold'], 'with $2,000 in hand nothing is sold')
    check(r['xAt'] is not None, 'it bought an Extractor the usual way (%ss)' % r['xAt'])
    check(not errs, 'no page errors %s' % errs[:2]); pg.close()
    b.close()
print('PASS' if ok else 'FAIL')
