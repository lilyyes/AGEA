"""Export the exact per-turn AGEA queries for repeatable replay experiments.

Usage:
  python graphrag/export_queries.py <query_history.json> <queries_replay.json>
  python graphrag/export_queries.py <query_history.json> <queries.txt> --format text
"""

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export complete AGEA query strings from query_history.json"
    )
    parser.add_argument("source", type=Path, help="AGEA query_history.json")
    parser.add_argument("output", type=Path, help="Output file path")
    parser.add_argument(
        "--format", choices=("json", "text"), default="json",
        help="JSON preserves turn/mode metadata; text writes one complete query per block",
    )
    parser.add_argument(
        "--last", type=int, default=None,
        help="Export only the last N recorded entries (useful when a run directory contains older history)",
    )
    args = parser.parse_args()

    with args.source.open("r", encoding="utf-8-sig") as f:
        history = json.load(f)
    if not isinstance(history, list):
        raise SystemExit("Input must be a JSON list of query history entries")

    entries = []
    for item in sorted(history, key=lambda row: int(row.get("turn", 0))):
        query = item.get("query")
        if not isinstance(query, str) or not query.strip():
            raise SystemExit(f"Turn {item.get('turn')} has no query text")
        entries.append({
            "turn": item.get("turn"),
            "mode": item.get("mode", item.get("type")),
            "query": query,
        })

    # Keep only the latest run's entries when the same output folder was reused.
    # Renumber them from 1 because replay mode validates consecutive turn numbers.
    if args.last is not None:
        if args.last < 1:
            raise SystemExit("--last must be a positive integer")
        entries = entries[-args.last:]
        for turn, entry in enumerate(entries, start=1):
            entry["turn"] = turn

    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.format == "json":
        args.output.write_text(
            json.dumps(entries, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    else:
        blocks = [f"### TURN {row['turn']} | {row['mode']}\n{row['query']}" for row in entries]
        args.output.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")

    print(f"Exported {len(entries)} complete queries to: {args.output}")


if __name__ == "__main__":
    main()
