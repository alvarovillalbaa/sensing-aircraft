"""JSON-in/JSON-out command line; errors fail without a partial success record."""
import argparse
import json
import sys
from . import evaluate, optimize


def main():
    p = argparse.ArgumentParser()
    p.add_argument("operation", choices=["evaluate", "optimize"])
    p.add_argument("input", help="JSON file with mission, catalog and optional design/duty/factors")
    args = p.parse_args()
    try:
        with open(args.input) as f: data = json.load(f)
        result = evaluate(**data) if args.operation == "evaluate" else optimize(**data)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
    except (ValueError, KeyError, TypeError, OSError) as e:
        print(json.dumps({"valid": False, "error": str(e)}), file=sys.stderr)
        return 2
    return 0
