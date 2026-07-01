# Does Aiming for the Corner Actually Beat Aiming for the Middle?

A quick data dive into a common piece of soccer analysis wisdom — "aim for
the top corner" — using free, open shot-level event data from ~230 elite
men's international matches (World Cup 2018 & 2022, Euro 2020 & 2024).

## The question

Commentators love telling strikers to pick out the top corner. But corners
are a tiny target, right next to the frame boundary — miss by a foot and
it's a goal kick instead of a save. A broader, more central target gives
more margin for error, and if the keeper does get there, a saved shot
straight ahead is more likely to spill into a rebound than a shot tipped
around the post.

So: does aiming centrally actually pay off once you account for (a) fewer
total misses and (b) rebound chances created? Or does the higher raw
save-ability of central shots just... lose you more goals than it saves?

**Short answer: aiming centrally loses.** Shots that end up near a post or
the crossbar score at roughly **double** the rate of shots that end up in
the broad middle of the goal — and they don't even miss the frame more
often to compensate. Rebounds generated from saves are a real effect, but
far too small to close the gap. Full numbers below.

## Data

[StatsBomb open data](https://github.com/statsbomb/open-data) (free,
CC BY-NC-SA 4.0 license) — event-level data including shot end-location
coordinates (x, y, z) for every shot, i.e. where the ball actually crossed
the goal-line plane, even for shots that missed the frame entirely (e.g. a
shot that sails over the bar still has a recorded height).

Competitions used:

| Competition | Season | Matches |
|---|---|---|
| FIFA World Cup | 2018 | 64 |
| FIFA World Cup | 2022 | 64 |
| UEFA Euro | 2020 | ~51 |
| UEFA Euro | 2024 | ~51 |

**229 matches, 5,579 non-penalty open-play shots.** Penalties are excluded
— they're a fundamentally different decision problem (unpressured,
one-on-one, no defenders) and have already been studied extensively
(see Levitt et al.'s classic penalty-kick game theory papers).

## Method

### Zone classification

Every shot's endpoint (x, y, z in StatsBomb's yard-based pitch coordinates)
is classified into one of three target zones based on proximity to the
goal frame boundary:

- **`corner_target`** — within 1.3 yd of a post *and* within 0.6 yd of the
  bar (the classic "top corner")
- **`edge_target`** — within 1.3 yd of a post *or* the bar, not both
- **`middle_target`** — everything else (the broad central mass of the
  frame)

Shots that end up wildly off (skied more than ~6.7 yd over the bar, or more
than 6 yd wide of either post) are excluded from zone classification
entirely — those are mishits, not a meaningful "target," and including
them would just muddy the middle-target bucket with unrelated bad
technique.

### Rebound detection

For every shot saved by the keeper, we check whether the same team takes
another shot within 6 seconds. No tracking data is available in the free
dataset, so this is an event-data proxy, not a perfect measure — it'll
miss slower-developing second phases and occasionally catch an unrelated
late shot. Treat it as directionally useful, not precise.

### Expected value

Each zone's total value = direct goal rate + (save rate × rebound rate ×
league-average shot-conversion rate). The last term estimates the value of
"a rebound chance got created," using the overall sample's average
conversion rate as a stand-in for the quality of a generic follow-up shot.

## Results

**1. Overall shot outcomes** (n = 5,579, penalties excluded)

| Outcome | n | % |
|---|---|---|
| Off target | 1,810 | 32.4% |
| Blocked | 1,553 | 27.8% |
| Saved | 1,231 | 22.1% |
| **Goal** | **505** | **9.1%** |
| Wayward | 350 | 6.3% |
| Post | 107 | 1.9% |

**2. Outcome by target zone**

| Zone | n | Goal% | Saved% | Miss% | Post% |
|---|---|---|---|---|---|
| corner_target | 140 | **20.0%** | 21.4% | 37.1% | 21.4% |
| edge_target | 1,481 | **18.8%** | 35.1% | 40.9% | 5.2% |
| middle_target | 1,829 | **10.8%** | 38.3% | 50.8% | 0.0% |

Middle-target shots don't just score less — they also miss the frame
*more* often (50.8% vs. 37.1–40.9%), which is the opposite of the
"safer, more forgiving target" intuition.

**3. Rebound generation** (of shots that were saved)

| Zone | Rebound rate |
|---|---|
| corner_target | 6.7% |
| edge_target | 7.0% |
| middle_target | 8.2% |

Central shots do generate rebounds slightly more often when saved — the
one part of the original intuition that actually holds up in the data.

**4. Total expected value (goals + rebound credit)**

| Zone | Direct goal% | + Rebound EV | = Total EV |
|---|---|---|---|
| corner_target | 20.0% | +0.13% | **20.13%** |
| edge_target | 18.8% | +0.22% | **19.06%** |
| middle_target | 10.8% | +0.29% | **11.11%** |

The rebound bump for central shots (+0.29 percentage points) is nowhere
close to closing a ~9-point direct-scoring gap.

## Important caveats (read before citing this anywhere serious)

- **This is observational, not experimental.** We don't know what a
  player was actually *aiming* for — only where the ball ended up. A shot
  landing centrally is disproportionately likely to be a rushed, blocked,
  deflected, or off-balance effort, since those are exactly the
  situations where a player loses fine control over placement. A shot
  landing near the frame edge is disproportionately likely to be a
  composed, unpressured, well-struck effort. Some (maybe most) of the gap
  above is probably "who gets a clean look," not "aim here vs. aim
  there" as a pure tactical choice holding shot quality constant.
- **The rebound-window heuristic (6 seconds, same team) is crude.** It's
  an event-data proxy for a genuinely second-ball/rebound chance, not a
  verified rebound from tracking data.
- **Sample size for `corner_target` is small** (n=140) relative to the
  other buckets — take that row's numbers with more uncertainty than the
  others.
- A cleaner test would control for pre-shot pressure (StatsBomb freeze
  frames have defender/keeper positions at the moment of the shot) and
  restrict to low-pressure, unhurried shots, to isolate genuine placement
  *choice* from placement *consequence of a bad situation*. That's a
  natural next step, not done here.

## Reproducing this

```bash
pip install --break-system-packages requests  # only stdlib actually used, no deps needed

python 01_download_data.py    # pulls raw data from StatsBomb's open-data repo
python 02_extract_shots.py    # parses events -> data/shots.csv
python 03_analyze.py          # prints all four result tables above
```

`data/shots.csv` is included in this repo already, so you can skip
straight to `03_analyze.py` if you just want the numbers.

## Data license

Shot data is derived from [StatsBomb open data](https://github.com/statsbomb/open-data),
used under their [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
license terms — free for public, non-commercial research and analysis
with attribution. All credit for the underlying data collection goes to
StatsBomb.

## Background reading

This started as a rabbit hole from Steven Levitt's classic penalty-kick
game theory work (the "Freakonomics" middle-of-the-goal penalty finding)
and a related question about whether the same center-vs-corner logic
holds for *open-play* shooting, where — unlike penalties — a saved shot
can produce a rebound chance rather than just ending the possession.
