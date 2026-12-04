"""Launch Control CLI.

    python -m launch_control mission            # print this build's mission name
    python -m launch_control site --out _site   # build the mission web page
    python -m launch_control summary --range-safety success --systems-check success --liftoff success
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .board import render_site, summary_markdown
from .mission import current_seed, mission_for


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="launch_control", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", help="commit SHA to name the mission after (default: this build)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("mission", help="print the mission name")

    site = sub.add_parser("site", help="build the mission web page")
    site.add_argument("--out", type=Path, default=Path("_site"))

    summary = sub.add_parser("summary", help="print the mission status board as Markdown")
    for stage in ("range-safety", "systems-check", "liftoff"):
        summary.add_argument(f"--{stage}", default="skipped",
                             help="GitHub job result: success, failure, skipped or cancelled")

    args = parser.parse_args(argv)
    mission = mission_for(args.seed or current_seed())

    if args.command == "mission":
        print(f"{mission.callsign}  {mission.name}")
    elif args.command == "site":
        index = render_site(mission, args.out)
        print(f"🚀 {mission.name}: built {index}")
    elif args.command == "summary":
        results = {
            "range_safety": args.range_safety,
            "systems_check": args.systems_check,
            "liftoff": args.liftoff,
        }
        sys.stdout.write(summary_markdown(mission, results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
