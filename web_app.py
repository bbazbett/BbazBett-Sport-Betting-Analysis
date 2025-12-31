"""Lightweight Flask interface for browsing player prop trends in a browser."""

from os import environ
from pathlib import Path
from typing import Dict, List, Optional

from flask import Flask, render_template, request

from prop_hub import filter_records, load_records, summarize_groups

DATA_PATH = Path(environ.get("PROP_DATA_PATH", "data/sample_player_props.csv"))
app = Flask(__name__)


def _load_data() -> List:
    if not hasattr(app, "_records"):
        app._records = load_records(DATA_PATH)  # type: ignore[attr-defined]
    return app._records  # type: ignore[attr-defined]


def _options(records) -> Dict[str, List[str]]:
    return {
        "leagues": sorted({r.league for r in records}),
        "teams": sorted({r.team for r in records}),
        "players": sorted({r.player for r in records}),
        "stat_types": sorted({r.stat_type for r in records}),
        "seasons": sorted({str(r.season) for r in records}),
    }


def _parse_float(value: Optional[str]) -> Optional[float]:
    try:
        return float(value) if value else None
    except ValueError:
        return None


@app.route("/", methods=["GET"])
def index():
    records = _load_data()
    filters = {
        "league": request.args.get("league") or None,
        "team": request.args.get("team") or None,
        "player": request.args.get("player") or None,
        "season": int(request.args["season"]) if request.args.get("season") else None,
        "stat_type": request.args.get("stat_type") or None,
    }
    group_by = request.args.get("group_by", "player")
    prop_line_override = _parse_float(request.args.get("prop_line"))

    filtered = filter_records(records, **filters)
    summaries = summarize_groups(
        filtered,
        group_by=group_by,
        prop_line_override=prop_line_override,
        include_time_bins=True,
    )

    return render_template(
        "index.html",
        options=_options(records),
        filters=filters,
        group_by=group_by,
        prop_line_override=request.args.get("prop_line", ""),
        summaries=summaries,
        filtered_count=len(filtered),
        total_count=len(records),
        data_path=DATA_PATH,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(environ.get("PORT", 8000)), debug=False)
