"""Command line entry point."""
import argparse
import json
import sys
from pathlib import Path

from .analysis import analyze_csv


def main():
    parser = argparse.ArgumentParser(description="投開票所同票分析")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--a", required=True, help="候選人 A")
    parser.add_argument("--b", required=True, help="候選人 B")
    args = parser.parse_args()
    try:
        result = analyze_csv(args.csv, args.a, args.b)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
