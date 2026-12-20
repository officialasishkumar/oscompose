"""Turn the downloaded Compose files into the census numbers."""
from __future__ import annotations

import collections
import datetime
import json
import statistics
from pathlib import Path

from .parse import parse

SNAPSHOT = datetime.date(2026, 12, 20)


def releases(path: Path) -> dict[tuple, datetime.date]:
    out = {}
    for line in path.read_text().splitlines():
        tag, day = line.split("\t")
        parts = tag.split(".")
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            out[tuple(int(p) for p in parts)] = datetime.date.fromisoformat(day)
    return out


def run(raw: Path, rel_path: Path) -> dict:
    rel = releases(rel_path)
    index = [json.loads(line) for line in (raw / "index.jsonl").open()]
    c = collections.Counter()
    by_blob: dict[str, dict] = {}
    blob_repos = collections.Counter()
    for r in index:
        blob_repos[r["sha"]] += 1
        if r["sha"] not in by_blob:
            f = raw / "files" / (r["sha"] + ".yml")
            if not f.exists():
                c["missing_download"] += 1
                continue
            by_blob[r["sha"]] = parse(f.read_text(errors="replace"))
    c["index_rows"] = len(index)
    c["repos"] = len({r["repo"] for r in index})
    c["fork_rows"] = sum(1 for r in index if r.get("fork"))
    c["distinct_files"] = len(by_blob)
    c["copied_rows"] = sum(n for n in blob_repos.values() if n > 1)
    c["largest_copy_family"] = max(blob_repos.values())

    files = [(sha, p) for sha, p in by_blob.items() if p["ok"] and p["nodes"]]
    c["unparsed"] = sum(1 for p in by_blob.values() if not p["ok"])
    c["no_node_service"] = sum(1 for p in by_blob.values() if p["ok"] and not p["nodes"])
    c["files"] = len(files)

    tag_kind = collections.Counter()
    major = collections.Counter()
    minor = collections.Counter()
    ages, passwords = [], collections.Counter()
    pw_kind = collections.Counter()
    http = collections.Counter()
    f = collections.Counter()
    for sha, p in files:
        nodes = p["nodes"]
        n0 = nodes[0]
        f["multi_node"] += len(nodes) > 1
        tag = n0["tag"]
        tag_kind[tag["kind"]] += 1
        v = tag.get("version")
        if v and v[0] is not None:
            major[v[0]] += 1
            if v[1] is not None:
                minor[f"{v[0]}.{v[1]}"] += 1
        if tag["kind"] == "pinned" and tuple(v) in rel:
            ages.append((SNAPSHOT - rel[tuple(v)]).days)
            behind = sum(1 for k in rel if k[0] == v[0] and k[:2] == tuple(v[:2]) and k > tuple(v))
            f["pinned_with_newer_patch"] += behind > 0
            f["pinned_known_release"] += 1
        sec_off = any(n["security_disabled"] for n in nodes)
        f["security_disabled"] += sec_off
        f["demo_config_disabled"] += any(n["demo_config_disabled"] for n in nodes)
        f["single_node"] += any(n["single_node"] for n in nodes)
        f["memlock"] += all(n["memlock"] for n in nodes)
        f["heap_set"] += all(n["heap_mb"] for n in nodes)
        f["data_volume"] += all(n["data_volume"] for n in nodes)
        f["custom_config_mount"] += any(n["custom_config_mount"] for n in nodes)
        f["env_file"] += any(n["has_env_file"] for n in nodes)
        bind = "all-interfaces" if any(n["http_port"] == "all-interfaces" for n in nodes) else (
            "localhost" if any(n["http_port"] == "localhost" for n in nodes) else "none")
        http[bind] += 1
        f["open_and_no_security"] += bind == "all-interfaces" and sec_off
        kinds = {n["password"] for n in nodes}
        kind = next(k for k in ("literal", "variable-with-default", "variable", "empty", "absent") if k in kinds)
        pw_kind[kind] += 1
        for n in nodes:
            if n["password_literal"]:
                passwords[n["password_literal"]] += 1
                break
        # 2.12+ refuses to start the demo configuration without an admin password
        needs_pw = bool(v) and v[0] is not None and (v[0] > 2 or (v[0] == 2 and (v[1] or 0) >= 12))
        floating = tag["kind"] in ("latest", "untagged")
        if (needs_pw or floating) and not sec_off and not any(n["demo_config_disabled"] for n in nodes):
            f["needs_password"] += 1
            if kind == "absent" and not any(n["has_env_file"] or n["custom_config_mount"] or n["has_build"] for n in nodes):
                f["needs_password_but_none"] += 1
                f["needs_password_but_none_floating"] += floating
        if p["dashboards"]:
            f["with_dashboards"] += 1
            dv = p["dashboards"][0].get("version")
            if v and dv and v[0] is not None and dv[0] is not None and v[1] is not None and dv[1] is not None:
                f["dash_both_versioned"] += 1
                f["dash_version_mismatch"] += tuple(v[:2]) != tuple(dv[:2])
            f["dash_tag_kind_mismatch"] += (tag["kind"] in ("latest", "untagged")) != (p["dashboards"][0]["kind"] in ("latest", "untagged"))

    weak = sum(n for pw, n in passwords.items() if pw.lower() in ("admin", "password", "changeme") or len(pw) < 8)
    return {
        "snapshot": SNAPSHOT.isoformat(),
        "counts": dict(c), "files": len(files), "flags": dict(f),
        "tag_kind": dict(tag_kind), "major": {str(k): n for k, n in sorted(major.items())},
        "top_minor": minor.most_common(12),
        "pinned_age_days": {"n": len(ages), "median": statistics.median(ages) if ages else None,
                            "p25": statistics.quantiles(ages, n=4)[0] if len(ages) > 3 else None,
                            "p75": statistics.quantiles(ages, n=4)[2] if len(ages) > 3 else None,
                            "older_than_2y": sum(a > 730 for a in ages)},
        "http_port": dict(http), "password_kind": dict(pw_kind),
        "literal_passwords": {"files": sum(passwords.values()), "distinct": len(passwords),
                              "top5_share": sum(n for _, n in passwords.most_common(5)),
                              "top": passwords.most_common(8), "short_or_default": weak},
    }


if __name__ == "__main__":
    out = run(Path("results/raw"), Path("results/releases.tsv"))
    Path("results/summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
