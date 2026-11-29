# Turns every game report into the four tables the "Mini RTS game reports" dashboard draws (v5.83).
# Reports: tools/reports/*.json (saved from the game: pause menu or results screen, Save game report), and
# tools/reports/batches/*.jsonl (one report a line, from tools/sim/spectate_batch.py).
# Usage: python3 tools/reports/build_dashboard_data.py   -> tools/reports/dashboard/{games,sides,units,versus}.json
import json, glob, os, re, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(HERE, '..', '..', 'game.js')
OUT = os.path.join(HERE, 'dashboard')

# names and prices straight from the game, so the dashboard never drifts from it
src = open(GAME).read()
def table(name):
    m = re.search(r'^const ' + name + r' = (\{[^\n]*?\});', src, re.M)
    return json.loads(subprocess.check_output(['node', '-e', 'console.log(JSON.stringify(' + m.group(1) + '))']))
NAMES, COST = table('NAMES'), table('COST')
BUILDINGS = {'hq', 'barracks', 'refinery', 'factory', 'tech', 'mg', 'cannon', 'missile', 'laser', 'power', 'radar', 'medbay', 'wall', 'gate',
             'derrick', 'house', 'helipad', 'sam', 'reactor', 'satellite'}
STRIKES = {'napalm', 'barrage', 'fuel'}
FACTION = {'legion': 'Legion', 'ashen': 'Ashen'}

def kind(t): return 'building' if t in BUILDINGS else 'strike' if t in STRIKES else 'unit'
def name(t): return NAMES.get(t, {'napalm': 'Napalm Strike', 'barrage': 'Orbital Barrage', 'fuel': 'Fuel Depot blast'}.get(t, t))

reports = []
for f in sorted(glob.glob(os.path.join(HERE, '*.json'))):
    reports.append(('Your report', os.path.basename(f), json.load(open(f))))
for f in sorted(glob.glob(os.path.join(HERE, 'batches', '*.jsonl'))):
    tag = 'Test batch ' + os.path.basename(f).split('_')[1]
    for line in open(f):
        r = json.loads(line)
        if 'error' in r: continue
        reports.append((tag, os.path.basename(f) + '#' + str(r.get('seed')), r))

games, sides, units, versus = [], [], [], []
for source, ref, r in reports:
    spect = bool(r.get('spectated'))
    keys = ['blue', 'red'] if spect else ['you', 'enemy']
    fac = {k: r['factions'].get(k) for k in keys}
    res = r.get('result', '')
    if spect:
        m = re.match(r'The (\w+) won \((blue|red)\)', res)
        winner_side = m.group(2) if m else None
    else:
        winner_side = 'you' if res == 'win' else 'enemy' if res == 'lose' else None
    gid = (r.get('mission') or r['map']) + ' ' + r['saved'][:16].replace('T', ' ') + ('' if source == 'Your report' else ' #' + str(r.get('seed')))
    size = r['map'].replace('random-', '').split(' ')[0]
    games.append({'game': gid, 'date': r['saved'][:10], 'version': r.get('version'), 'source': source, 'kind': 'Spectate' if spect else 'You played',
                  'map': r['map'], 'size': size.capitalize(), 'difficulty': r.get('difficulty', '').capitalize(),
                  'blue': FACTION.get(fac[keys[0]], fac[keys[0]]), 'red': FACTION.get(fac[keys[1]], fac[keys[1]]),
                  'winner': FACTION.get(fac[winner_side], winner_side) if winner_side else 'Unfinished',
                  'minutes': round(r.get('secs', r.get('secondsPlayed', 0)) / 60, 1)})
    for k in keys:
        s = r['stats'][k]; f = FACTION.get(fac[k], fac[k])
        sides.append({'game': gid, 'source': source, 'faction': f, 'side': k, 'won': 1 if winner_side == k else 0, 'finished': 1 if winner_side else 0,
                      'earned': s['earned'], 'troopsMade': s['units'], 'buildingsMade': s['buildings'], 'troopsLost': s['unitsLost'],
                      'buildingsLost': s['buildingsLost'], 'kills': s['kills'], 'destroyed': s['destroyed']})
        made = r.get('made', {}).get(k, {}); built = (r.get('built') or {}).get(k, {}); lost = r.get('lost', {}).get(k, {}); hits = r.get('byUnit', {}).get(k, {})
        for t in sorted(set(made) | set(built) | set(lost) | set(hits)):
            if t in ('civilian', 'house', 'airlift'): continue
            h = hits.get(t, {})
            row = {'game': gid, 'source': source, 'faction': f, 'type': t, 'name': name(t), 'kind': kind(t),
                   'made': made.get(t, 0) + built.get(t, 0), 'lost': lost.get(t, 0), 'kills': h.get('kills', 0), 'killValue': h.get('killValue', 0),
                   'cost': COST.get(t, 0)}
            if row['made'] or row['lost'] or row['kills']: units.append(row)
        for killer, victims in (r.get('whoKilled', {}).get(k, {}) or {}).items():
            for victim, n in victims.items():
                versus.append({'game': gid, 'source': source, 'faction': f, 'killer': name(killer), 'victim': name(victim), 'kills': n})

os.makedirs(OUT, exist_ok=True)
for nm, rows in (('games', games), ('sides', sides), ('units', units), ('versus', versus)):
    with open(os.path.join(OUT, nm + '.json'), 'w') as fh:
        fh.write('[\n' + ',\n'.join(json.dumps(x, separators=(',', ':')) for x in rows) + '\n]\n')
    print(nm, len(rows), 'rows')
