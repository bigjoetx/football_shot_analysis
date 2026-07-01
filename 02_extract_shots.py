"""
02_extract_shots.py

Parses raw StatsBomb event data (data/events/*.json) into a flat shots
dataset (data/shots.csv), with each shot classified by where its
trajectory crossed the goal-line plane, and flagged for whether it
generated a "rebound" (a follow-up shot by the same team within 6
seconds of a save).

GOAL GEOMETRY (StatsBomb pitch coordinates, in yards):
    Goal line:  x = 120
    Goal width: y in [36, 44]   (8 yards wide, centered at y=40)
    Goal height: z in [0, 2.67] (8 feet)

ZONE CLASSIFICATION
    For any shot whose 3D end_location we can read (StatsBomb records
    the trajectory endpoint even for shots that miss the frame, e.g. a
    shot that sails over the bar still has an x,y,z endpoint -- it's
    just z > 2.67):

        corner_target  -- within 1.3 yd of a post AND within 0.6 yd of
                           the bar (i.e. a "top corner" attempt)
        edge_target    -- within 1.3 yd of a post OR within 0.6 yd of
                           the bar, but not both
        middle_target  -- everything else (the broad central mass of
                           the frame)

    Two filters are applied before classifying, to avoid mistaking a
    badly mishit shot for a deliberate "central" attempt:
        - shots that end up more than 4 yards above the bar (wildly
          skied) are excluded from zone classification
        - shots that end up more than 6 yards beyond either post
          (wild shanks, not realistic "attempts" at any target) are
          excluded from zone classification

    Penalties are excluded throughout (this dataset is about open-play
    shot selection only).

REBOUND DETECTION
    For every shot with outcome "Saved" / "Saved to Post", we check
    whether the same team takes another shot within 6 seconds. This is
    a proxy for "did this save produce a genuine second chance" -- it
    will miss rebounds that are recycled through a longer buildup, and
    will occasionally catch a coincidental late shot, but is a
    reasonable first-pass signal from event data alone (no tracking
    data available in the free open dataset).

Usage:
    python 02_extract_shots.py

Output:
    data/shots.csv
"""

import csv
import glob
import json
import os

GOAL_Y_MIN, GOAL_Y_MAX = 36.0, 44.0
GOAL_Z_MAX = 2.67

NEAR_POST_YD = 1.3
NEAR_BAR_YD = 0.6
MAX_SKY_YD = 4.0       # exclude shots that end >4yd above the bar
MAX_WIDE_YD = 6.0      # exclude shots that end >6yd beyond either post

EVENTS_DIR = "data/events"
OUT_PATH = "data/shots.csv"


def ts_to_seconds(ts: str) -> float:
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def classify_zone(y: float, z: float):
    """Return a target-zone label, or None if this endpoint is too
    wild to represent a meaningful placement attempt."""
    if z > GOAL_Z_MAX + MAX_SKY_YD:
        return None
    if y < GOAL_Y_MIN - MAX_WIDE_YD or y > GOAL_Y_MAX + MAX_WIDE_YD:
        return None

    dist_to_post = min(abs(y - GOAL_Y_MIN), abs(y - GOAL_Y_MAX))
    dist_to_bar = abs(GOAL_Z_MAX - z)
    near_post = dist_to_post <= NEAR_POST_YD
    near_bar = dist_to_bar <= NEAR_BAR_YD

    if near_post and near_bar:
        return "corner_target"
    elif near_post or near_bar:
        return "edge_target"
    else:
        return "middle_target"


def extract_match_shots(events: list) -> list:
    events = sorted(events, key=lambda e: e.get("index", 0))
    shots = []

    for e in events:
        if e.get("type", {}).get("name") != "Shot":
            continue
        shot = e.get("shot", {})
        if shot.get("type", {}).get("name") == "Penalty":
            continue  # penalties analyzed separately, not part of this study

        outcome = shot.get("outcome", {}).get("name")
        end_loc = shot.get("end_location")
        xg = shot.get("statsbomb_xg")
        team = e.get("team", {}).get("name")
        period = e.get("period")
        ts_sec = ts_to_seconds(e["timestamp"]) + (period - 1) * 3000
        idx = e.get("index")

        zone = None
        end_x = end_y = end_z = None
        if end_loc and len(end_loc) == 3:
            end_x, end_y, end_z = end_loc
            zone = classify_zone(end_y, end_z)

        on_target = outcome in ("Goal", "Saved", "Saved to Post")

        shots.append({
            "match_id": None,  # filled in by caller
            "index": idx,
            "team": team,
            "outcome": outcome,
            "xg": xg,
            "end_x": end_x, "end_y": end_y, "end_z": end_z,
            "zone": zone,
            "on_target": on_target,
            "period": period,
            "ts_sec": ts_sec,
        })

    # rebound detection: same-team shot within 6s of a save
    for i, r in enumerate(shots):
        r["rebound_generated"] = ""
        if r["outcome"] not in ("Saved", "Saved to Post"):
            continue
        rebound = False
        for r2 in shots[i + 1:]:
            if r2["ts_sec"] - r["ts_sec"] > 6:
                break
            if r2["team"] == r["team"]:
                rebound = True
                break
        r["rebound_generated"] = rebound

    return shots


def main():
    all_rows = []
    files = glob.glob(os.path.join(EVENTS_DIR, "*.json"))
    print(f"Processing {len(files)} match files...")

    for mf in files:
        match_id = os.path.basename(mf).replace(".json", "")
        with open(mf) as f:
            events = json.load(f)
        rows = extract_match_shots(events)
        for r in rows:
            r["match_id"] = match_id
        all_rows.extend(rows)

    fieldnames = ["match_id", "index", "team", "outcome", "xg",
                  "end_x", "end_y", "end_z", "zone", "on_target",
                  "period", "ts_sec", "rebound_generated"]

    with open(OUT_PATH, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(all_rows)

    print(f"Wrote {len(all_rows)} shots to {OUT_PATH}")


if __name__ == "__main__":
    main()
