"""Small, offline build reports for phones and code reviews."""
import argparse
import ast
import json
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIMIT = 2 ** 20
SECRET = re.compile(r"(?i)authorization|(?:password|passwd|secret|token|api[_-]?key)\s*['\"]?\s*[:=]|bearer\s+|sk-[\w-]{12,}|gh[pousr]_\w+")
ERROR = re.compile(r"(?i)error|fail|exception|fatal|ошиб|traceback|assert")
ANSI = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")


def compact(raw, budget=1600):
    """Keep distinct failures before routine lines. Budget covers UTF-8 body."""
    if len(raw) > LIMIT or budget < 64 or budget > 65536:
        raise ValueError("Invalid input size or budget")
    rows = {}
    clean = []
    hidden = 0
    private = False
    for i, line in enumerate(raw.decode("utf-8", "replace").splitlines(), 1):
        line = ANSI.sub("", line).strip()
        if "-----BEGIN" in line and "PRIVATE KEY" in line:
            private = True
        if private or SECRET.search(line):
            hidden += 1
            if "-----END" in line and "PRIVATE KEY" in line:
                private = False
            continue
        if line:
            clean.append(line)
            count = rows.get(line, (0, 0))[0]
            rows[line] = (count + 1, i)
    ordered = sorted(rows, key=lambda s: (bool(ERROR.search(s)), rows[s][1]), reverse=True)
    chosen = []
    left = budget
    truncated = 0
    for line in ordered:
        count, number = rows[line]
        prefix = f"L{number} x{count} "
        space = left - len(prefix) - 1
        if space < 8:
            break
        data = line.encode()
        if len(data) > space:
            line = data[:space-3].decode("utf-8", "ignore") + "..."
            truncated += 1
        item = prefix + line
        left -= len(item.encode()) + 1
        chosen.append((number, item))
    body = "\n".join(s for _, s in sorted(chosen))
    plain = "\n".join(clean)
    if len(plain.encode()) <= budget and len(plain.encode()) < len(body.encode()):
        body = plain
        chosen = rows
        truncated = 0
    return dict(input_bytes=len(raw), body_bytes=len(body.encode()), hidden_lines=hidden,
                omitted_unique=len(rows)-len(chosen), shortened=truncated, body=body)


def run(op, raw=b"", budget=1600):
    if op == "summary":
        return compact(raw, budget)
    if op == "status":
        return dict(os=platform.system(), python=platform.python_version(),
                    free_gib=round(shutil.disk_usage(ROOT).free / 2**30, 2))
    if op == "scan":
        failures = []
        total = 0
        skipped = 0
        for path in sorted(Path.cwd().glob("*.py")):
            if path.is_symlink() or not path.is_file() or total >= 200:
                skipped += 1
                continue
            try:
                with path.open("rb") as stream:
                    data = stream.read(LIMIT+1)
                if len(data) > LIMIT:
                    skipped += 1
                    continue
                total += 1
                ast.parse(data)
            except SyntaxError as exc:
                failures.append(f"SyntaxError {path.name} L{exc.lineno}")
            except (OSError, ValueError, RecursionError):
                failures.append(f"ReadError {path.name}")
        return dict(exit_code=int(bool(failures or skipped or not total)), parsed=total,
                    skipped=skipped, errors=len(failures),
                    **compact("\n".join(failures).encode(), budget))
    if op == "check":
        start = time.monotonic()
        result = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "test_pocket.py")],
                                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=30)
        return dict(exit_code=result.returncode, elapsed_ms=round((time.monotonic()-start)*1000),
                    **compact(result.stdout[-LIMIT:], budget))
    raise ValueError("Unknown operation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("status", "check", "summary", "scan"))
    parser.add_argument("--budget", type=int, default=1600)
    parser.add_argument("--text", action="store_true", help="Print report body only")
    args = parser.parse_args()
    if args.text and args.op in ("status", "scan"):
        parser.error("--text requires check or summary")
    raw = sys.stdin.buffer.read(LIMIT+1) if args.op == "summary" else b""
    try:
        report = run(args.op, raw, args.budget)
    except (ValueError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))
    output = report["body"] if args.text else json.dumps(report, ensure_ascii=False, indent=2)
    sys.stdout.buffer.write(output.encode() + (b"" if args.text else b"\n"))
    return report.get("exit_code", 0)


if __name__ == "__main__":
    sys.exit(main())
