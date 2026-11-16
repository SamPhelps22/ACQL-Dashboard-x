"""ACQL pool analysis, 2026 season - read-only, on a scratch copy of the database.

Scores four cards on every decided game under the pool's own crediting
(Game.winner already has the pool line applied):
    Phelpy's real card, Deadeye's kept card, the market-only card, the crowd's majority card
and looks at the lined (heavy-favourite) games on their own.

Usage: python acql_pool_analysis.py <project root> <out json>
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1])
out_path = Path(sys.argv[2])
sys.path.insert(0, str(root))

tmp = Path(tempfile.mkdtemp(prefix="acql-audit-"))
from acql import store  # noqa: E402
from acql.ui.pages import base as pagebase  # noqa: E402

pagebase.log_path = lambda: tmp / "log.txt"
shutil.copy2(root / "data" / "acql.db", tmp / "acql.db")
store.use(tmp / "acql.db")
try:
    from acql import rawarchive
    rawarchive.use(tmp / "raw")
except Exception as exc:  # noqa: BLE001
    print("rawarchive not redirected:", exc)

from acql import analytics  # noqa: E402
from acql.config import Settings  # noqa: E402
from acql.feeds import oddslock, results  # noqa: E402
from acql.model import known, pricing  # noqa: E402
from acql.model.predictions import team_code  # noqa: E402
from acql.models import same_team  # noqa: E402
from acql.names import AliasTable  # noqa: E402
from acql.pool import cards, me, picks  # noqa: E402
from acql.repository import load_season  # noqa: E402

season = load_season(Settings.load(), AliasTable.load(), online=False)
year = results.season_year(season)
me_key = me.key(season)
me_name = " ".join((me.display(season) or me.NAME).split()).casefold()
print(f"season {year}: {len(season.players)} coaches, weeks {sorted(season.weeks)}, me={me_key!r}")


def code(x):
    return team_code(x) or " ".join(str(x or "").split()).casefold()


weeks_out, lined_rows, game_rows = [], [], []
for n in sorted(season.weeks):
    week = season.weeks[n]
    games = sorted(week.games, key=lambda g: g.index)
    decided = [g for g in games if g.played]
    if not decided:
        continue
    sheet = picks.load(n)
    my_coach = None
    if sheet is not None:
        my_coach = next((c for c in sheet.coaches if " ".join(c.split()).casefold() == me_name), None)
    snap = cards.model(n)
    snap_status = "none"
    take = {}
    if snap is not None:
        snap = cards.aligned(snap, cards._slate(week.games))
        take = snap.plain or snap.take
        lock = oddslock.lock_time(year, n)
        snap_status = "rebuilt" if snap.rebuilt else ("saved before lock" if snap.at and snap.at <= lock else "saved late")
    try:
        prices = {p.game.index: p for p in pricing.price_week(season, n, games)}
    except Exception as exc:  # noqa: BLE001
        print(f"week {n}: pricing failed {exc!r}")
        prices = {}
    kept = known.kept(year, n) or {}
    tally = {"mine": [0, 0], "deadeye_card": [0, 0], "deadeye_replay": [0, 0], "market": [0, 0], "crowd": [0, 0],
             "favourite_always": [0, 0], "underdog_on_lined": [0, 0]}
    for g in decided:
        win = code(g.winner)
        tie = win == "tie"
        row = sheet.game_for(g.away, g.home) if sheet is not None else None
        p = prices.get(g.index)
        lined = g.line is not None
        rec = {"week": n, "game": g.index, "matchup": g.label, "lined": lined, "winner": g.winner}
        # mine
        mine = row.picks.get(my_coach, "") if (row is not None and my_coach) else ""
        if mine:
            tally["mine"][1] += 1
            tally["mine"][0] += code(mine) == win
            rec["mine_right"] = code(mine) == win
        # Deadeye's kept card
        side = take.get(g.index, "")
        if side:
            tally["deadeye_card"][1] += 1
            tally["deadeye_card"][0] += code(side) == win
            rec["deadeye_right"] = code(side) == win
        # market-only and Deadeye re-priced
        if p is not None and p.base is not None:
            m = analytics.predict_margin(g, p.base)
            if m is not None:
                tally["market"][1] += 1
                tally["market"][0] += code(m.pick) == win
                rec["market_pick"], rec["market_right"], rec["market_chance"] = m.pick, code(m.pick) == win, m.chance
            d = p.prediction()
            if d is not None:
                tally["deadeye_replay"][1] += 1
                tally["deadeye_replay"][0] += code(d.pick) == win
                rec["replay_right"], rec["replay_chance"] = code(d.pick) == win, d.chance
                rec["replay_differs_from_market"] = (m is not None and code(m.pick) != code(d.pick))
            fav = (g.line_favourite if lined else (g.home if p.base >= 0 else g.away))
            tally["favourite_always"][1] += 1
            tally["favourite_always"][0] += code(fav) == win
        # the crowd
        if row is not None:
            counts = {}
            for team in row.picks.values():
                if code(team):
                    counts[code(team)] = counts.get(code(team), 0) + 1
            if counts:
                top = max(counts, key=counts.get)
                total = sum(counts.values())
                tally["crowd"][1] += 1
                tally["crowd"][0] += top == win
                rec["crowd_share_on_winner"] = counts.get(win, 0) / total
                rec["crowd_right"] = top == win
                if lined:
                    rec["crowd_on_favourite"] = counts.get(code(g.line_favourite), 0) / total
        if lined:
            fav_home = same_team(g.line_favourite, g.home)
            fav_credited = code(g.line_favourite) == win
            tally["underdog_on_lined"][1] += 1
            tally["underdog_on_lined"][0] += not fav_credited
            base = p.base if p is not None else None
            fav_market = None if base is None else (base if fav_home else -base)
            need = analytics.line_need(g.line)
            margin_final = None
            if g.home_points is not None and g.away_points is not None:
                margin_final = (g.home_points - g.away_points) * (1 if fav_home else -1)
            lined_rows.append({**rec, "pool_line": g.line, "need": need, "favourite": g.line_favourite,
                               "market_fav_margin": fav_market,
                               "gap": None if fav_market is None else round(fav_market - g.line, 2),
                               "fav_credited": fav_credited, "fav_final_margin": margin_final,
                               "mine_on_fav": (code(mine) == code(g.line_favourite)) if mine else None,
                               "deadeye_on_fav": (code(side) == code(g.line_favourite)) if side else None,
                               "p_fav_market": None if fav_market is None else analytics.cover_chance(fav_market, need)})
        game_rows.append(rec)
    field = [int(l.regular_wins or 0) for l in week.lines.values() if l.total_wins]
    field_total = [int(l.total_wins or 0) for l in week.lines.values() if l.total_wins]
    my_line = week.lines.get(me_key)
    weeks_out.append({
        "week": n, "games": len(games), "decided": len(decided), "lined": sum(g.line is not None for g in games),
        "sheet": sheet is not None, "card_status": snap_status, "known_frozen": bool(kept.get("frozen")),
        "my_regular": my_line.regular_wins if my_line else None, "my_total": my_line.total_wins if my_line else None,
        "field_n": len(field), "field_mean_regular": round(sum(field) / len(field), 2) if field else None,
        "field_best_total": max(field_total, default=None),
        "my_place": (1 + sum(1 for v in field_total if v > (my_line.total_wins or 0))) if my_line and field_total else None,
        **{k: v for k, v in tally.items()},
    })

store.use(None)
out_path.write_text(json.dumps({"year": year, "weeks": weeks_out, "lined": lined_rows, "games": game_rows},
                               indent=1, default=str), encoding="utf-8")

print("\nweek gms lined | mine  card(status)            replay market crowd favAlways | field mean  my place")
tot = {}
for w in weeks_out:
    def f(k):
        a, b = w[k]
        t = tot.setdefault(k, [0, 0]); t[0] += a; t[1] += b
        return f"{a:>2}/{b:<2}"
    print(f"{w['week']:>4} {w['decided']:>3} {w['lined']:>5} | {f('mine')} {f('deadeye_card')} ({w["card_status"]:<17}) "
          f"{f('deadeye_replay')} {f('market')} {f('crowd')} {f('favourite_always')} | "
          f"{w['field_mean_regular']}  {w['my_place']}/{w['field_n']}  frozen={w['known_frozen']}")
print("totals:", {k: f"{a}/{b} = {a / b:.3f}" for k, (a, b) in tot.items() if b})

print(f"\nLined games decided: {len(lined_rows)}")
if lined_rows:
    fav = sum(r["fav_credited"] for r in lined_rows)
    print(f"  favourite credited {fav}/{len(lined_rows)} = {fav / len(lined_rows):.3f}")
    crowd = [r["crowd_on_favourite"] for r in lined_rows if r.get("crowd_on_favourite") is not None]
    if crowd:
        print(f"  crowd's average share on the favourite: {sum(crowd) / len(crowd):.3f} over {len(crowd)} games")
    for name, test in (("gap >= +1 (market fav bigger than pool line)", lambda g: g >= 1),
                       ("gap within 1", lambda g: abs(g) < 1),
                       ("gap <= -1 (pool line bigger than market)", lambda g: g <= -1)):
        sub = [r for r in lined_rows if r["gap"] is not None and test(r["gap"])]
        if sub:
            print(f"  {name}: {len(sub)} games, favourite credited {sum(r['fav_credited'] for r in sub)}")
    for who in ("mine_on_fav", "deadeye_on_fav"):
        sub = [r for r in lined_rows if r[who] is not None]
        onfav = [r for r in sub if r[who]]
        right = sum((r[who] and r["fav_credited"]) or (not r[who] and not r["fav_credited"]) for r in sub)
        print(f"  {who}: took favourite {len(onfav)}/{len(sub)}, right {right}/{len(sub)}")
    mk = [r for r in lined_rows if r.get("market_right") is not None]
    print(f"  market-only card on lined games: {sum(r['market_right'] for r in mk)}/{len(mk)}")
    exact = [r for r in lined_rows if r["fav_final_margin"] is not None and r["fav_final_margin"] == r["need"]
             and float(r["pool_line"]).is_integer()]
    print(f"  favourite won by exactly a whole-number line (credited to favourite by rule): {len(exact)}")
    whole = sum(float(r["pool_line"]).is_integer() for r in lined_rows)
    print(f"  whole-number pool lines: {whole}/{len(lined_rows)}; pool lines seen: "
          f"{sorted(set(r['pool_line'] for r in lined_rows))}")
straight = [r for r in game_rows if not r["lined"]]
print(f"\nStraight games decided: {len(straight)}")
for k in ("mine_right", "deadeye_right", "market_right", "crowd_right"):
    sub = [r for r in straight if r.get(k) is not None]
    if sub:
        print(f"  {k}: {sum(r[k] for r in sub)}/{len(sub)} = {sum(r[k] for r in sub) / len(sub):.3f}")
diff = [r for r in game_rows if r.get("replay_differs_from_market")]
print(f"\nGames where re-priced Deadeye and the market-only card take different sides: {len(diff)}"
      f"; Deadeye right {sum(r['replay_right'] for r in diff)}, market right {sum(r['market_right'] for r in diff)}")
