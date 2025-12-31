"""Interactive hub for exploring player prop trends across leagues.

The script ships with a small sample dataset in ``data/sample_player_props.csv`` but
can ingest any CSV with matching columns. Use the CLI flags to slice by league,
team, player, season, and stat type to understand how often a player clears a
prop line and when during the game it tends to happen.
"""

import argparse
import csv
import datetime as dt
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional


@dataclass
class PropRecord:
    league: str
    player: str
    team: str
    season: int
    game_date: dt.date
    opponent: str
    stat_type: str
    stat_value: float
    prop_line: float
    time_bin: str


def load_records(csv_path: Path) -> List[PropRecord]:
    """Load prop records from a CSV file.

    The CSV must include the columns produced in ``data/sample_player_props.csv``.
    """

    records: List[PropRecord] = []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            records.append(
                PropRecord(
                    league=row["league"].strip(),
                    player=row["player"].strip(),
                    team=row["team"].strip(),
                    season=int(row["season"]),
                    game_date=dt.datetime.strptime(row["game_date"], "%Y-%m-%d").date(),
                    opponent=row["opponent"].strip(),
                    stat_type=row["stat_type"].strip(),
                    stat_value=float(row["stat_value"]),
                    prop_line=float(row["prop_line"]),
                    time_bin=row["time_bin"].strip(),
                )
            )
    return records


def filter_records(
    records: Iterable[PropRecord],
    *,
    league: Optional[str],
    team: Optional[str],
    player: Optional[str],
    season: Optional[int],
    stat_type: Optional[str],
) -> List[PropRecord]:
    """Filter records using simple, case-insensitive matching."""

    filtered: List[PropRecord] = []
    for record in records:
        if league and record.league.lower() != league.lower():
            continue
        if team and record.team.lower() != team.lower():
            continue
        if player and record.player.lower() != player.lower():
            continue
        if season and record.season != season:
            continue
        if stat_type and record.stat_type.lower() != stat_type.lower():
            continue
        filtered.append(record)
    return filtered


def summarize_groups(
    records: Iterable[PropRecord],
    *,
    group_by: str,
    prop_line_override: Optional[float],
    include_time_bins: bool,
) -> List[Dict[str, object]]:
    """Summarize grouped records as structured data for CLI or web views."""

    grouped: Dict[str, List[PropRecord]] = defaultdict(list)
    for record in records:
        key = getattr(record, group_by)
        grouped[key].append(record)

    summaries: List[Dict[str, object]] = []
    for key, group in sorted(grouped.items()):
        line = prop_line_override or statistics.mean([g.prop_line for g in group])
        hit_count = sum(1 for g in group if g.stat_value >= line)
        miss_count = len(group) - hit_count
        hit_rate = hit_count / len(group)
        average_stat = statistics.mean([g.stat_value for g in group])
        median_stat = statistics.median([g.stat_value for g in group])
        summary: Dict[str, object] = {
            "bucket": key,
            "games": len(group),
            "prop_line": line,
            "hit_count": hit_count,
            "miss_count": miss_count,
            "hit_rate": hit_rate,
            "average_stat": average_stat,
            "median_stat": median_stat,
            "stat_type": group[0].stat_type if group_by != "stat_type" else key,
        }
        if include_time_bins:
            summary["time_bins"] = collect_time_bins(group, line)
        summaries.append(summary)
    return summaries


def describe_groups(
    records: Iterable[PropRecord],
    *,
    group_by: str,
    prop_line_override: Optional[float],
    show_time_bins: bool,
) -> str:
    """Build a human-readable summary for the requested grouping."""

    summaries = summarize_groups(
        records,
        group_by=group_by,
        prop_line_override=prop_line_override,
        include_time_bins=show_time_bins,
    )

    if not summaries:
        return "No data matches the provided filters."

    lines: List[str] = []
    for summary in summaries:
        lines.append(
            f"{group_by.title()}: {summary['bucket']}\n"
            f"  Games: {summary['games']} | Hit rate vs {summary['prop_line']:.1f}: {summary['hit_rate']:.1%}"
            f" (hits: {summary['hit_count']}, misses: {summary['miss_count']})\n"
            f"  Avg {summary['stat_type']}: {summary['average_stat']:.1f}"
            f" | Median: {summary['median_stat']:.1f}\n"
        )
        if show_time_bins:
            lines.append("  Time-of-hit breakdown:")
            for detail in summary.get("time_bins", []):
                lines.append(
                    f"    - {detail['time_bin']}: hit {detail['hit_rate']:.0%}"
                    f" of {detail['games']} games (avg stat: {detail['average_stat']:.1f})"
                )
    return "\n".join(lines)


def collect_time_bins(records: List[PropRecord], prop_line: float) -> List[Dict[str, object]]:
    """Return a hit-rate breakdown by time bin as structured data."""

    bucket: Dict[str, List[PropRecord]] = defaultdict(list)
    for record in records:
        bucket[record.time_bin].append(record)

    bins: List[Dict[str, object]] = []
    for time_bin, games in sorted(bucket.items()):
        hits = sum(1 for g in games if g.stat_value >= prop_line)
        avg_value = statistics.mean(g.stat_value for g in games)
        hit_rate = hits / len(games)
        bins.append(
            {
                "time_bin": time_bin,
                "games": len(games),
                "hit_rate": hit_rate,
                "average_stat": avg_value,
            }
        )
    return bins


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate player props by team, player, and stat with seasonal timing insights."
        )
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/sample_player_props.csv"),
        help="CSV file with prop history (defaults to the bundled sample).",
    )
    parser.add_argument("--league", help="Filter by league (e.g., NFL, NBA).")
    parser.add_argument("--team", help="Filter by team name.")
    parser.add_argument("--player", help="Filter by player name.")
    parser.add_argument("--season", type=int, help="Restrict to a single season.")
    parser.add_argument("--stat", dest="stat_type", help="Filter by stat type.")
    parser.add_argument(
        "--prop-line",
        dest="prop_line",
        type=float,
        help="Override the prop line used for hit-rate calculations.",
    )
    parser.add_argument(
        "--group-by",
        choices=["team", "player", "stat_type"],
        default="player",
        help="How to bucket results in the output table.",
    )
    parser.add_argument(
        "--show-time-bins",
        action="store_true",
        help="Include when during games props are typically cleared.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    records = load_records(args.data)
    filtered = filter_records(
        records,
        league=args.league,
        team=args.team,
        player=args.player,
        season=args.season,
        stat_type=args.stat_type,
    )
    summary = describe_groups(
        filtered,
        group_by=args.group_by,
        prop_line_override=args.prop_line,
        show_time_bins=args.show_time_bins,
    )
    print(summary)


if __name__ == "__main__":
    main()
