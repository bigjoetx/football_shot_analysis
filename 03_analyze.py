"""
03_analyze.py

Runs the actual analysis on data/shots.csv:

  1. Basic shot-outcome breakdown (goal / saved / blocked / off-target /
     post rates) across the whole sample.
  2. Outcome rates by target zone (corner_target / edge_target /
     middle_target), including shots that missed the frame entirely --
     this is the key table testing whether "aim broad and central"
     reduces the miss rate relative to "aim for the corner/edge."
  3. Rebound-generation rate by zone: given a shot was saved, how often
     does the same team get a follow-up shot within 6 seconds?
  4. A combined expected-value table that credits each zone with both
     its direct goal rate AND the expected value of rebounds it
     generates (rebound_rate x league-average shot-conversion rate),
     to see whether rebound generation is large enough to close the
     gap between zones.

Usage:
    python 03_analyze.py
"""

import csv
from collections import defaultdict

IN_PATH = "data/shots.csv"

ZONES = ["corner_target", "edge_target", "middle_target"]


def load_rows():
    with open(IN_PATH) as f:
        return list(csv.DictReader(f))


def section(title):
    print("\n" + "=" * len(title))
    print(title)
    print("=" * len(title))


def basic_breakdown(rows):
    section("1. OVERALL SHOT OUTCOMES (excl. penalties)")
    total = len(rows)
    counts = defaultdict(int)
    for r in rows:
        counts[r["outcome"]] += 1
    for k, v in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {k:20s} {v:5d}  ({100*v/total:.1f}%)")
    print(f"  {'TOTAL':20s} {total:5d}")


def zone_breakdown(rows):
    section("2. OUTCOME RATES BY TARGET ZONE (incl. shots that missed the frame)")
    zone_out = defaultdict(lambda: defaultdict(int))
    for r in rows:
        if r["zone"] in ZONES:
            zone_out[r["zone"]][r["outcome"]] += 1

    print(f"{'Zone':15s} {'n':>5s} {'Goal%':>7s} {'Saved%':>7s} {'Miss%':>7s} {'Post%':>6s}")
    results = {}
    for zone in ZONES:
        d = zone_out[zone]
        tot = sum(d.values())
        goal = d.get("Goal", 0)
        saved = d.get("Saved", 0) + d.get("Saved to Post", 0) + d.get("Saved Off Target", 0)
        missed = d.get("Off T", 0) + d.get("Wayward", 0)
        post = d.get("Post", 0)
        print(f"{zone:15s} {tot:5d} {100*goal/tot:6.1f}% {100*saved/tot:6.1f}% "
              f"{100*missed/tot:6.1f}% {100*post/tot:5.1f}%")
        results[zone] = {"n": tot, "goal_pct": 100*goal/tot, "saved_pct": 100*saved/tot}
    return results


def rebound_breakdown(rows):
    section("3. REBOUND GENERATION (given the shot was saved)")
    saved = [r for r in rows if r["outcome"] in ("Saved", "Saved to Post") and r["zone"] in ZONES]
    zone_reb = defaultdict(lambda: [0, 0])
    for r in saved:
        zone_reb[r["zone"]][1] += 1
        if r["rebound_generated"] == "True":
            zone_reb[r["zone"]][0] += 1

    rates = {}
    for zone in ZONES:
        reb, tot = zone_reb[zone]
        rate = 100 * reb / tot if tot else 0
        print(f"  {zone:15s} rebound rate: {rate:5.1f}%  ({reb}/{tot} saved shots)")
        rates[zone] = rate
    return rates


def combined_ev(rows, zone_stats, rebound_rates):
    section("4. TOTAL EXPECTED VALUE (direct goals + rebound-adjusted value)")
    overall_conv = 100 * sum(1 for r in rows if r["outcome"] == "Goal") / len(rows)
    print(f"League-average shot-conversion rate (value assigned to a generated "
          f"rebound chance): {overall_conv:.1f}%\n")

    print(f"{'Zone':15s} {'DirectGoal%':>12s} {'+ReboundEV':>11s} {'=TotalEV%':>10s}")
    for zone in ZONES:
        goal_pct = zone_stats[zone]["goal_pct"]
        saved_pct = zone_stats[zone]["saved_pct"]
        reb_rate = rebound_rates[zone]
        reb_ev = (saved_pct/100) * (reb_rate/100) * (overall_conv/100) * 100
        total = goal_pct + reb_ev
        print(f"{zone:15s} {goal_pct:11.1f}% {reb_ev:10.2f}% {total:9.2f}%")


def main():
    rows = load_rows()
    basic_breakdown(rows)
    zone_stats = zone_breakdown(rows)
    rebound_rates = rebound_breakdown(rows)
    combined_ev(rows, zone_stats, rebound_rates)


if __name__ == "__main__":
    main()
