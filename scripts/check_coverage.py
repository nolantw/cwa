"""Report line and branch coverage separately and enforce minimum percentages."""

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="coverage JSON report")
    parser.add_argument("--label", default="coverage")
    parser.add_argument("--lines", type=float, default=0.0, help="minimum line %%")
    parser.add_argument("--branches", type=float, default=0.0, help="minimum branch %%")
    options = parser.parse_args()

    totals = json.loads(options.report.read_text())["totals"]
    lines = 100 * totals["covered_lines"] / totals["num_statements"]
    branches = 100 * totals["covered_branches"] / totals["num_branches"]
    print(f"{options.label}: {lines:.2f}% lines, {branches:.2f}% branches")

    failures = [
        f"{name} coverage {value:.2f}% is below {minimum:.2f}%"
        for name, value, minimum in (
            ("line", lines, options.lines),
            ("branch", branches, options.branches),
        )
        if value < minimum
    ]
    for failure in failures:
        print(failure, file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
