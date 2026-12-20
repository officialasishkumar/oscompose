"""Find Compose files on GitHub that run an OpenSearch image, and download them.

Uses the GitHub code search API (1,000 results per query), split by file size so
that every bucket stays under the cap.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

QUERY = "opensearchproject/opensearch filename:compose"
EXTS = ("yml", "yaml")
# byte ranges; narrow where files are dense
BOUNDS = [0, 300, 450, 600, 750, 900, 1050, 1200, 1350, 1500, 1700, 1900, 2100, 2400, 2700,
          3000, 3400, 3800, 4300, 4900, 5600, 6500, 7600, 9000, 11000, 14000, 19000, 30000, 384000]


def gh(args: list[str]) -> dict:
    for attempt in range(6):
        p = subprocess.run(["gh", "api", "-X", "GET", *args], capture_output=True, text=True)
        if p.returncode == 0:
            return json.loads(p.stdout)
        if "rate limit" in p.stderr.lower() or "secondary" in p.stderr.lower() or "403" in p.stderr:
            time.sleep(30 + 15 * attempt)
            continue
        time.sleep(5)
    raise RuntimeError(p.stderr[:300])


def search(out: Path) -> int:
    seen: dict[str, dict] = {}
    if out.exists():
        for line in out.open():
            r = json.loads(line)
            seen[r["repo"] + "/" + r["path"]] = r
    for ext in EXTS:
        for lo, hi in zip(BOUNDS, BOUNDS[1:]):
            q = f"{QUERY} extension:{ext} size:{lo}..{hi - 1}"
            page, total = 1, None
            while True:
                d = gh(["search/code", "-f", f"q={q}", "-f", "per_page=100", "-f", f"page={page}"])
                total = d.get("total_count", 0)
                for it in d.get("items", []):
                    key = it["repository"]["full_name"] + "/" + it["path"]
                    seen[key] = {"repo": it["repository"]["full_name"], "path": it["path"],
                                 "sha": it["sha"], "url": it["url"],
                                 "fork": it["repository"].get("fork", False)}
                time.sleep(6.5)
                if page * 100 >= min(total, 1000) or not d.get("items"):
                    break
                page += 1
            print(f"{ext} {lo}-{hi}: total={total} have={len(seen)}", file=sys.stderr, flush=True)
    with out.open("w") as f:
        for r in seen.values():
            f.write(json.dumps(r) + "\n")
    return len(seen)


def _fetch(r: dict, dest: Path) -> bool:
    name = dest / (r["sha"] + ".yml")
    if name.exists():
        return True
    ref = r["url"].split("?ref=")[-1]
    url = f"https://raw.githubusercontent.com/{r['repo']}/{ref}/{urllib.request.quote(r['path'])}"
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "oscompose-census"})
            name.write_bytes(urllib.request.urlopen(req, timeout=30).read())
            return True
        except Exception:
            time.sleep(2)
    return False


def download(index: Path, dest: Path, workers: int = 8) -> int:
    dest.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in index.open()]
    with ThreadPoolExecutor(workers) as ex:
        ok = sum(ex.map(lambda r: _fetch(r, dest), rows))
    return ok


if __name__ == "__main__":
    raw = Path("results/raw")
    raw.mkdir(parents=True, exist_ok=True)
    n = search(raw / "index.jsonl")
    print("indexed", n, file=sys.stderr)
    print("downloaded", download(raw / "index.jsonl", raw / "files"), file=sys.stderr)
