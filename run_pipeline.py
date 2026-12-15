"""Run collect -> clean -> taxonomy -> evaluate.

Use --offline to skip downloading and rebuild from the saved copies in data/raw/.
"""
import argparse
import sys

from src import clean, collect, evaluate, taxonomy


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="skip the download step")
    args = parser.parse_args()

    steps = [("collect", collect.main), ("clean", clean.main),
             ("taxonomy", taxonomy.main), ("evaluate", evaluate.main)]
    if args.offline:
        steps = steps[1:]
    for name, step in steps:
        print(f"== {name}", flush=True)
        code = step()
        if code:
            print(f"pipeline stopped: {name} failed", file=sys.stderr)
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
