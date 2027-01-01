"""GitHub Actions entry point. Never export test names or report text."""
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review import compare, read, blocked


def main():
    gate = os.environ.get("ENABLE_GATE", "true").lower()
    if gate not in ("true", "false"):
        print("Invalid gate setting")
        return 2
    try:
        counts = compare(read(os.environ["BASE_REPORT"]), read(os.environ["NEW_REPORT"]))["counts"]
    except (ValueError, KeyError, OSError, ET.ParseError):
        print("Invalid or missing JUnit input. Run review.py locally for diagnostics.")
        return 2
    stop = blocked(counts)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        for name in ("regressions", "missing"):
            print(f"{name}={counts[name]}", file=out)
        print(f"blocked={str(stop).lower()}", file=out)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
        print("## Pocket CI\n\n| Result | Tests |\n|---|---:|", file=out)
        for k, v in counts.items():
            print(f"| {k.replace('_', ' ')} | {v} |", file=out)
    print("Differential gate:", "issues found" if stop else "clear")
    return int(stop and gate == "true")


if __name__ == "__main__":
    sys.exit(main())
