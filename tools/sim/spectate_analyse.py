# Summarises spectate_batch.py results: python3 sim/spectate_analyse.py <results.jsonl> <game.js>  (wins by faction, value killed per $1 by unit, tech timings, strikes)
import json, sys, re, statistics as st
from collections import defaultdict
src = open(sys.argv[2]).read()
COST = {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", re.search(r"const COST = \{([^}]*)\}", src).group(1))}
rows = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
errs = [r for r in rows if 'error' in r]; rows = [r for r in rows if 'error' not in r]
wins = defaultdict(int); lens = []; timeouts = 0
fmt = lambda s: '-' if s is None else f"{s//60}:{s%60:02d}"
made = defaultdict(lambda: defaultdict(int)); lost = defaultdict(lambda: defaultdict(int)); kv = defaultdict(lambda: defaultdict(int)); kills = defaultdict(lambda: defaultdict(int))
tech = defaultdict(lambda: defaultdict(list)); strikes = defaultdict(list); earned = defaultdict(list)
for r in rows:
    res = r.get('result') or ''
    fac = r['factions']
    if r['over'] in (None, 'timeout') or 'won' not in res: timeouts += 1
    else:
        side = 'blue' if '(blue)' in res else 'red'; wins[fac[side]] += 1; lens.append(r['secs'])
    for side, team in (('blue', 0), ('red', 1)):
        f = fac[side]; earned[f].append(r['stats'][side]['earned'] / max(1, r['secs']) * 600)
        for t, n in r['made'][side].items(): made[f][t] += n
        for t, n in r['lost'][side].items(): lost[f][t] += n
        for t, d in r['byUnit'][side].items(): kv[f][t] += d['killValue']; kills[f][t] += d['kills']
        for k in ('reactor', 'satellite', 'laser', 'missile', 'veil', 'heavy'):
            tech[f][k].append(r['first'][str(team)].get(k) if isinstance(r['first'], dict) and str(team) in r['first'] else r['first'][team].get(k))
        strikes[f].append(len(r['strikes'][team]))
print(f"games {len(rows)} (errors {len(errs)}), timeouts at 40 min {timeouts}")
print("wins:", dict(wins), " median length", fmt(int(st.median(lens))) if lens else '-')
for f in ('legion', 'ashen'): print(f"  {f}: income per 10 min median ${int(st.median(earned[f]))}")
print("\nvalue killed per $1 spent (units made >= 3):")
for f in ('legion', 'ashen'):
    out = []
    for t, n in made[f].items():
        if t in ('extractor', 'engineer', 'settler') or n < 3 or t not in COST: continue
        out.append((kv[f][t] / (n * COST[t]), t, n, lost[f][t], kills[f][t]))
    out.sort(reverse=True)
    print(f" {f}:"); [print(f"   {t:10s} {v:4.2f}  made {n:3d}  lost {l:3d} ({100*l//n}%)  kills {k}") for v, t, n, l, k in out]
print("\ntech (games where it came / median time):")
for f in ('legion', 'ashen'):
    s = []
    for k, v in tech[f].items():
        got = [x for x in v if x is not None]
        if got: s.append(f"{k} {len(got)}/{len(v)} @{fmt(int(st.median(got)))}")
    print(f"  {f}: " + ', '.join(s) + f"; strikes per game {st.mean(strikes[f]):.1f}")
