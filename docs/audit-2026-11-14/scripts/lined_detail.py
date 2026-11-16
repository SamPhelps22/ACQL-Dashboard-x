"""Detail on the lined games from acql_pool.json. Usage: python -I lined_detail.py <acql_pool.json>"""
import json
import math
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
rows = d["lined"]
print("wk  matchup                                  line  mktFav   gap  pFav  favFinal credited crowdFav mine deadeye")
for r in rows:
    print(f"{r['week']:>2}  {r['matchup'][:38]:<38} {r['pool_line']:>5} "
          f"{'' if r['market_fav_margin'] is None else format(r['market_fav_margin'], '>6.1f')} "
          f"{'' if r['gap'] is None else format(r['gap'], '>5.1f')} "
          f"{'' if r['p_fav_market'] is None else format(r['p_fav_market'], '>5.2f')} "
          f"{str(r['fav_final_margin']):>8} {str(r['fav_credited']):>8} "
          f"{'' if r.get('crowd_on_favourite') is None else format(r['crowd_on_favourite'], '>7.2f')} "
          f"{'fav' if r['mine_on_fav'] else ('dog' if r['mine_on_fav'] is not None else '?'):>4} "
          f"{'fav' if r['deadeye_on_fav'] else ('dog' if r['deadeye_on_fav'] is not None else '?'):>6}")
have = [r for r in rows if r["p_fav_market"] is not None]
n = len(have)
exp = sum(r["p_fav_market"] for r in have)
var = sum(r["p_fav_market"] * (1 - r["p_fav_market"]) for r in have)
act = sum(r["fav_credited"] for r in have)
print(f"\n{n} lined games with a market number: favourite credited {act}, market-implied expectation {exp:.1f} "
      f"(sd {math.sqrt(var):.1f}); z = {(act - exp) / math.sqrt(var):+.2f}")
gaps = sorted(r["gap"] for r in have)
print(f"gap (market favourite margin - pool line): mean {sum(gaps) / n:+.2f}, median {gaps[n // 2]:+.1f}, "
      f"min {gaps[0]:+.1f}, max {gaps[-1]:+.1f}")
print(f"mean market p(fav credited) {exp / n:.3f}; crowd on favourite "
      f"{sum(r['crowd_on_favourite'] for r in have if r.get('crowd_on_favourite') is not None) / n:.3f}")
# what each simple rule would have scored on lined games
rules = {
    "always the underdog": lambda r: False,
    "always the favourite": lambda r: True,
    "market side (p_fav > .5 -> favourite)": lambda r: r["p_fav_market"] > 0.5,
    "the crowd's majority": lambda r: (r.get("crowd_on_favourite") or 0) > 0.5,
}
for name, rule in rules.items():
    right = sum(rule(r) == r["fav_credited"] for r in have)
    print(f"  {name:<40} {right}/{n}")
for who in ("mine_on_fav", "deadeye_on_fav"):
    sub = [r for r in have if r[who] is not None]
    print(f"  {who:<40} {sum(r[who] == r['fav_credited'] for r in sub)}/{len(sub)}  (took the favourite {sum(r[who] for r in sub)})")
# by week: expected points from the crowd's split vs the market
by = {}
for r in have:
    by.setdefault(r["week"], []).append(r)
print("\nweek: lined games, fav credited, crowd avg on fav, market avg p(fav)")
for w, rs in sorted(by.items()):
    print(f"  {w:>2}: {len(rs)}  {sum(r['fav_credited'] for r in rs)}  "
          f"{sum(r.get('crowd_on_favourite') or 0 for r in rs) / len(rs):.2f}  {sum(r['p_fav_market'] for r in rs) / len(rs):.2f}")
