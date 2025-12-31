# BbazBett-Sport-Betting-Analysis

Lightweight command-line hub for exploring player prop trends across NFL and NBA
using a simple CSV dataset. The included `prop_hub.py` script lets you slice by
league, team, player, season, and stat type, then summarize hit rates versus a
prop line and show when during games a prop most often clears. A minimal web
interface (`web_app.py`) exposes the same filters in a browser for quick,
point-and-click exploration.

## Quick start

```bash
python prop_hub.py --help
```

Run an example query focused on a single player with timing details:

```bash
python prop_hub.py --league NFL --player "Patrick Mahomes II" --stat passing_yards --show-time-bins
```

Group results by team across leagues while overriding the prop line used for
hit-rate calculations:

```bash
python prop_hub.py --prop-line 30 --group-by team
```

## Web browser interface

Install Flask once (it is the only dependency):

```bash
python -m pip install flask
```

Start the browser-friendly app (binds to port 8000 by default):

```bash
python web_app.py
```

Then open `http://localhost:8000` to sort and filter props by league, team,
player, season, stat type, and groupings without touching the terminal.

## Data format

The sample dataset lives at `data/sample_player_props.csv` and demonstrates the
required columns:

- `league` (e.g., NFL, NBA)
- `player`
- `team`
- `season` (numeric year)
- `game_date` (YYYY-MM-DD)
- `opponent`
- `stat_type` (points, passing_yards, etc.)
- `stat_value` (numeric result)
- `prop_line` (line used to judge hit/miss)
- `time_bin` (when in the game the prop was reached)

You can replace this CSV with your own prop history while keeping the same
headers to reuse the hub.
