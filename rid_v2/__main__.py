"""Run RID's matched observer experiments from the repository root."""

import argparse
import json

from .experiments import CONDITIONS, run_suite


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=["all", *CONDITIONS], default="all")
    parser.add_argument("--steps", type=int, default=240, help="turns per arm (default 240)")
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(10)),
                        help="distinct integer seeds (default 0 through 9)")
    parser.add_argument("--trace", action="store_true",
                        help="include every transition and prediction in the JSON")
    args = parser.parse_args()
    scenarios = None if args.scenario == "all" else [args.scenario]
    try:
        report = run_suite(args.seeds, args.steps, scenarios, include_trace=args.trace)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
