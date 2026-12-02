# v5.96 (your call): Continue. A game in progress (skirmish, spectated or campaign) is saved on the phone every 10 s, when the page
# is hidden or closed and when you exit to the menu. The main menu (and a mission's briefing) then offers Continue, which picks it up,
# even after a reload, and on another map than the menu is set to. A finished game is wiped.
# Usage: python3 tests/test_continue.py <game folder> <port>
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
SNAPF = """window.snap=()=>JSON.stringify({ t: +game.time.toFixed(2), n: game.ents.length, units: game.ents.filter(e=>isUnit(e)).length, bld: game.ents.filter(e=>isBuilding(e)&&e.team!==NEUTRAL).length,
  cr: game.credits.map(c=>Math.round(c)), hp: Math.round(game.ents.reduce((a,e)=>a+e.hp,0)), ore: Math.round(game.ore.reduce((a,o)=>a+o.amount,0)), spec: !!game.spectate,
  mission: game.mission ? game.mission.id : null, over: !!game.over, paused: !!game.paused, overlay: ui.overlay.style.display, known: game.ai.known instanceof Map ? game.ai.known.size : -1,
  wave: !!(game.ai.waveTarget && [...game.ai.known.values()].includes(game.ai.waveTarget)), exp: fog[0].exp.reduce((a,b)=>a+b,0), map: mapChoice + ':' + mapNumber })"""
SNAP = SNAPF + '; snap()'
def run(pg, secs): pg.evaluate("for (let i=0;i<20*%d;i++) update(0.05)" % secs)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); url = f'http://127.0.0.1:{sys.argv[2]}/index.html'
    pg.goto(url); pg.evaluate("localStorage.clear(); localStorage.setItem('mini-rts-map','huge'); localStorage.setItem('mini-rts-difficulty','hard')")
    # 1. a skirmish you play: 4 minutes in (the computer plays your side for you, so there's something to save), then exit to the menu
    pg.goto(url); pg.wait_for_timeout(800)
    check(pg.evaluate("$('menuContinue').style.display") == 'none', 'no Continue on the main menu with nothing saved')
    pg.click('#menuSkirmish'); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    pg.evaluate("game.spectate=true; game.ai0={ timer: 0.5, attacking: false, known: new Map(), scout: null, exploreTarget: null }"); run(pg, 240); pg.evaluate("game.spectate=false")
    a = json.loads(pg.evaluate(SNAPF + "; const s=snap(); setPaused(true); pm.toMenu.click(); pm.toMenu.click(); s")); pg.wait_for_timeout(200)
    size = pg.evaluate("(localStorage.getItem(SAVE_KEY)||'').length")
    lbl = pg.evaluate("$('menuContinue').style.display + '|' + $('menuContinue').textContent")
    check(lbl.startswith('|Continue'), 'exit to menu: the main menu offers Continue (%s)' % lbl)
    check(0 < size < 2500000, 'saved game size %d KB' % (size // 1024))
    # 2. reload (as closing the app), then Continue
    pg.goto(url); pg.wait_for_timeout(800)
    check(pg.evaluate("$('menuContinue').style.display") == '', 'after a reload the main menu still offers Continue')
    c = json.loads(pg.evaluate(SNAPF + "; $('menuContinue').click(); snap()")); print(a, c, sep='\n')
    same = all(a[k] == c[k] for k in ('n', 'units', 'bld', 'cr', 'hp', 'ore', 'known', 'exp')) and abs(a['t'] - c['t']) < 0.06
    check(same, 'Continue: the same game, time, units, buildings, money, health, ore, fog and the computer\'s memory')
    check(c['wave'] == a['wave'], 'the computer\'s attack target is still the one in its memory (shared object kept: %s)' % c['wave'])
    check(not c['paused'] and c['overlay'] == 'none', 'and it is running, menu gone')
    run(pg, 60); d = json.loads(pg.evaluate(SNAP))
    check(d['t'] > c['t'] + 55 and not errs, 'it plays on for a minute without errors (%s)' % errs[:2])
    # 3. saved when the page is hidden; Continue from a menu set to another map reloads onto the saved map
    d = json.loads(pg.evaluate(SNAPF + "; localStorage.removeItem(SAVE_KEY); document.dispatchEvent(new Event('visibilitychange')); window.dispatchEvent(new Event('pagehide')); localStorage.setItem('mini-rts-map','classic'); snap()"))
    pg.goto(url); pg.wait_for_timeout(800)
    check(pg.evaluate("mapChoice") == 'classic', 'menu now on the Classic map')
    pg.click('#menuContinue'); pg.wait_for_timeout(1500)
    e = json.loads(pg.evaluate(SNAP)); e['t'] = pg.evaluate("game.time - (performance.now() - window.__t0)/1000") if False else e['t']
    check(e['map'].startswith('huge') and 0 <= e['t'] - d['t'] < 3 and e['n'] >= d['n'] - 3, 'Continue reloads onto the Huge map and picks the game up (%s at %s s)' % (e['map'], e['t']))
    # 4. a finished game is wiped
    pg.evaluate("endGame(true)"); pg.wait_for_timeout(100)
    check(pg.evaluate("localStorage.getItem(SAVE_KEY)") is None, 'a finished game is wiped (no Continue)')
    # 5. spectating
    pg.goto(url); pg.wait_for_timeout(800); pg.click('#menuSkirmish'); pg.click('#ovSpectate'); pg.wait_for_timeout(200); pg.evaluate("specSpeed=4"); run(pg, 120)
    s1 = json.loads(pg.evaluate(SNAPF + "; saveGameNow(); snap()")); pg.goto(url); pg.wait_for_timeout(800); s2 = json.loads(pg.evaluate(SNAPF + "; $('menuContinue').click(); snap()"))
    check(s2['spec'] and s2['n'] == s1['n'] and pg.evaluate("$('panel').style.display") == 'none' and pg.evaluate("specSpeed") == 4, 'a spectated game continues as one (no build panel, speed 4x kept)')
    # 6. campaign: Legion 3, its briefing offers Continue
    pg.evaluate("localStorage.setItem('mini-rts-campaign','legion3')"); pg.goto(url); pg.wait_for_timeout(800); pg.click('#ovBtn'); pg.wait_for_timeout(200)
    pg.evaluate("for (let i=0;i<20*12;i++) update(0.05); const st=game.ents.find(e=>e.team===0&&e.type==='settler'); if (st) deploy(st); for (let i=0;i<20*4;i++) update(0.05); for (const e of game.ents) if (e.team===0) e.hp=e.maxHp=1e9"); run(pg, 60)
    m1 = json.loads(pg.evaluate(SNAPF + "; saveGameNow(); snap()")); print(m1); pg.goto(url); pg.wait_for_timeout(800)
    bt = pg.evaluate("$('ovContinue').style.display + '|' + $('ovContinue').textContent")
    check(bt.startswith('|Continue'), 'the mission briefing offers Continue (%s)' % bt)
    m2 = json.loads(pg.evaluate(SNAPF + "; $('ovContinue').click(); snap()")); run(pg, 30)
    check(m2['mission'] == 'legion3' and m2['n'] == m1['n'] and 0 <= m2['t'] - m1['t'] < 0.5, 'Legion 3 continues (%s ents at %s s)' % (m2['n'], m2['t']))
    # 7. leave the campaign: the main menu's Continue goes back into the mission
    pg.evaluate("saveGameNow(); localStorage.removeItem('mini-rts-campaign')"); pg.goto(url); pg.wait_for_timeout(800)
    pg.click('#menuContinue'); pg.wait_for_timeout(1500); m3 = json.loads(pg.evaluate(SNAP))
    check(m3['mission'] == 'legion3' and not m3['paused'], 'from the main menu, Continue goes back into Legion 3 (%s)' % m3['mission'])
    check(not errs, 'no page errors %s' % errs[:2])
    pg.evaluate("localStorage.clear()")
    b.close()
print('PASS' if ok else 'FAIL')
