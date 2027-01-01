"""Compare two complete JUnit XML reports without executing the tested code."""
import argparse
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from pocket import compact

MAX = 8 * 1024 * 1024


def read(path):
    with Path(path).open("rb") as f:
        data = f.read(MAX + 1)
    if len(data) > MAX:
        raise ValueError("Report exceeds 8 MiB")
    text = data.decode("utf-8-sig")
    if "<!DOCTYPE" in text or "\x00" in text:
        raise ValueError("Unsupported XML")
    root = ET.fromstring(text)
    for node in root.iter():
        node.tag = node.tag.split("}")[-1]
    if root.tag not in ("testsuite", "testsuites"):
        raise ValueError("Expected JUnit XML")
    totals = {}
    for node in reversed(list(root.iter())):
        fail = int(node.tag == "testcase" and node.find("failure") is not None)
        err = int(node.tag == "testcase" and node.find("error") is not None)
        for child in node:
            a, b = totals.pop(child)
            fail += a
            err += b
        if node.tag in ("testsuite", "testsuites"):
            if int(node.get("failures", "0")) > fail or int(node.get("errors", "0")) > err:
                raise ValueError("Suite reports failures or errors without matching cases")
        totals[node] = (fail, err)
    result = {}
    for case in root.iter("testcase"):
        key = (case.get("classname", ""), case.get("name", ""))
        if not key[1] or key in result:
            raise ValueError("Missing or duplicate test ID. Compare one suite per job.")
        failures = [n for n in case if n.tag in ("failure", "error")]
        if failures and case.find("skipped") is not None:
            raise ValueError("Ambiguous test result")
        state = "failed" if failures else "skipped" if case.find("skipped") is not None else "passed"
        result[key] = (state, failures)
    if not result:
        raise ValueError("Empty report")
    return result


def compare(before, after, details=False):
    groups = {k: [] for k in ("regressions", "new_failures", "still_failing",
                               "recovered", "missing", "now_skipped", "added_skipped",
                               "added_passes", "resumed", "unchanged")}
    for key in sorted(before.keys() | after.keys()):
        old = before.get(key, ("absent", []))[0]
        new, errors = after.get(key, ("absent", []))
        if new == "absent":
            group = "missing"
        elif new == "failed":
            group = {"failed": "still_failing", "passed": "regressions"}.get(old, "new_failures")
        elif old == new:
            group = "unchanged"
        elif new == "skipped":
            group = "added_skipped" if old == "absent" else "now_skipped"
        else:
            group = {"failed": "recovered", "absent": "added_passes", "skipped": "resumed"}[old]
        item = dict(classname=key[0], name=key[1], before=old, after=new)
        if details and errors:
            message = "\n".join((n.get("message", "") + "\n" + (n.text or "")) for n in errors)
            item["excerpt"] = compact(message.encode()[:65536], 480)["body"]
        groups[group].append(item)
    return dict(baseline=len(before), current=len(after),
                counts={k: len(v) for k, v in groups.items()},
                changes={k: v for k, v in groups.items() if v and k != "unchanged"})


def blocked(counts):
    return any(counts[k] for k in ("regressions", "new_failures", "missing", "now_skipped"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("current")
    parser.add_argument("--details", action="store_true", help="Include local log excerpts")
    parser.add_argument("--gate", action="store_true", help="Fail for new failures or lost coverage")
    args = parser.parse_args()
    try:
        report = compare(read(args.baseline), read(args.current), args.details)
    except (OSError, ValueError, ET.ParseError) as err:
        parser.error(str(err))
    print(json.dumps(report, indent=2))
    return int(args.gate and blocked(report["counts"]))


if __name__ == "__main__":
    sys.exit(main())
