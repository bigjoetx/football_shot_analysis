"""
01_download_data.py

Downloads match lists and event data from StatsBomb's free open-data
repository (https://github.com/statsbomb/open-data) for a set of major
men's international tournaments.

Competitions used (chosen for shot volume + elite-level quality):
    - FIFA World Cup 2018   (competition_id=43, season_id=3)
    - FIFA World Cup 2022   (competition_id=43, season_id=106)
    - UEFA Euro 2020        (competition_id=55, season_id=43)
    - UEFA Euro 2024        (competition_id=55, season_id=282)

~230 matches, ~5,600 non-penalty open-play shots.

Usage:
    python 01_download_data.py

Output:
    data/matches/{comp}_{season}.json   -- one file per competition/season
    data/events/{match_id}.json         -- one file per match (event stream)
    data/match_ids.txt                  -- flat list of all match ids pulled
"""

import json
import os
import urllib.request
import time

BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"

COMPETITIONS = [
    (43, 106),   # FIFA World Cup 2022
    (43, 3),     # FIFA World Cup 2018
    (55, 43),    # UEFA Euro 2020
    (55, 282),   # UEFA Euro 2024
]

MATCHES_DIR = "data/matches"
EVENTS_DIR = "data/events"


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url) as resp:
        return resp.read()


def main():
    os.makedirs(MATCHES_DIR, exist_ok=True)
    os.makedirs(EVENTS_DIR, exist_ok=True)

    match_ids = []

    for comp_id, season_id in COMPETITIONS:
        url = f"{BASE}/matches/{comp_id}/{season_id}.json"
        print(f"Fetching match list: comp={comp_id} season={season_id}")
        raw = fetch(url)
        path = os.path.join(MATCHES_DIR, f"{comp_id}_{season_id}.json")
        with open(path, "wb") as f:
            f.write(raw)
        matches = json.loads(raw)
        match_ids.extend(m["match_id"] for m in matches)

    print(f"Total matches found: {len(match_ids)}")

    with open("data/match_ids.txt", "w") as f:
        f.write("\n".join(str(m) for m in match_ids))

    for i, mid in enumerate(match_ids, 1):
        out_path = os.path.join(EVENTS_DIR, f"{mid}.json")
        if os.path.exists(out_path):
            continue
        url = f"{BASE}/events/{mid}.json"
        raw = fetch(url)
        with open(out_path, "wb") as f:
            f.write(raw)
        if i % 25 == 0:
            print(f"  downloaded {i}/{len(match_ids)}")
        time.sleep(0.05)  # be polite to raw.githubusercontent.com

    print("Done.")


if __name__ == "__main__":
    main()
