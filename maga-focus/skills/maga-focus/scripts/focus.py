"""Read local input only. Output is untrusted data for human review."""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit


def shortlist(rows, revision, limit, offset=0):
    """Only rank current, pre-redacted queue findings. Preserve evidence IDs."""
    found = {}
    for row in rows:
        if row["revision"] != revision:
            continue
        key = (row["resource"], row["check"], row["id"])
        if not all(isinstance(s, str) and 0 < len(s) <= 128 for s in key):
            raise ValueError("use short nonempty IDs")
        rank = ["block", "fail", "unknown", "pass"].index(row["status"])
        found[key] = min(rank, found.get(key, 4))
    ordered = sorted(found, key=lambda k: (found[k], k))
    return dict(revision=revision, unique=len(found), remaining=max(0,len(found)-offset-limit),
                urgent=sum(v < 2 for v in found.values()),
                items=[dict(resource=k[0], check=k[1], id=k[2],
                            status=("block","fail","unknown","pass")[found[k]])
                       for k in ordered[offset:offset+limit]])


def catalog(lines, topic, no_key, limit):
    section = ""
    seen = set()
    for line in lines:
        if line.startswith("#"):
            section = line.lstrip("# ").strip()
        cols = line.strip().strip("|").split("|")
        if len(cols) < 5 or topic.strip().casefold() != section.casefold():
            continue
        m = re.search(r"\[([^\]]+)\]\((https://[^\s)]+)\)", cols[0])
        auth, https, cors = [v.strip(" `\r\n") for v in cols[2:5]]
        if not m or https.lower() != "yes" or (no_key and auth.lower() != "no"):
            continue
        url = m[2].rstrip("/")
        u = urlsplit(url)
        if not u.hostname or u.username is not None or u.query or url in seen:
            continue
        seen.add(url)
        yield dict(name=m[1][:80], docs=url, auth=auth, cors=cors)
        if len(seen) >= limit:
            break


class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = {"title": [], "h1": [], "description": [], "canonical": [], "robots": []}
        self.active = None
        self.missing_alt = 0

    def handle_starttag(self, tag, attrs):
        a = {k:v or "" for k,v in attrs}
        if tag in ("title", "h1"):
            self.active = tag
            self.values[tag].append("")
        if tag == "img" and "alt" not in a:
            self.missing_alt += 1
        name = a.get("name","").lower()
        if tag == "meta" and name in ("description","robots"):
            self.values[name].append(a.get("content",""))
        if tag == "link" and "canonical" in a.get("rel","").lower().split():
            self.values["canonical"].append(a.get("href",""))

    def handle_endtag(self, tag):
        if tag == self.active:
            self.active = None

    def handle_data(self, data):
        if self.active:
            self.values[self.active][-1] += data

    def report(self):
        return dict(counts={k:len(v) for k,v in self.values.items()},
                    empty_or_absent=[k for k,v in self.values.items() if k != "robots"
                                     and (not v or any(not x.strip() for x in v))],
                    noindex=any(re.search(r"\b(noindex|none)\b",x,re.I) for x in self.values["robots"]),
                    missing_alt=self.missing_alt)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["api","triage","seo"])
    p.add_argument("key", nargs="?")
    p.add_argument("--no-key", action="store_true")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--offset", type=int, default=0)
    a = p.parse_args()
    if a.offset < 0 or (a.offset and a.mode != "triage"):
        p.error("offset must be nonnegative and only applies to triage")
    if not 1 <= a.limit <= 20 or (a.mode != "seo" and not (a.key or "").strip()):
        p.error("provide a topic/revision and a limit of 1..20")
    sys.stdin.reconfigure(encoding="utf-8")
    if a.mode == "api":
        result = list(catalog(sys.stdin, a.key, a.no_key, a.limit))
    elif a.mode == "triage":
        result = shortlist((json.loads(s) for s in sys.stdin if s.strip()), a.key, a.limit, a.offset)
    else:
        audit = Audit()
        audit.feed(sys.stdin.read())
        audit.close()
        result = audit.report()
    print(json.dumps(result))
