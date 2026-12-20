"""oscompose check FILE...: report how a Compose file runs OpenSearch."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .parse import parse


def findings(node: dict) -> list[str]:
    out = []
    tag, v = node["tag"], node["tag"].get("version")
    if node["security_disabled"]:
        out.append("security plugin is disabled: no TLS, no authentication")
        if node["http_port"] == "all-interfaces":
            out.append("port 9200 is published on every host interface with security off; bind it to 127.0.0.1")
    elif node["http_port"] == "all-interfaces":
        out.append("port 9200 is published on every host interface")
    if tag["kind"] in ("latest", "untagged", "major-only"):
        out.append(f"image tag is not pinned ({tag['kind']}); the node version changes on pull")
    needs_pw = tag["kind"] in ("latest", "untagged") or (
        v and v[0] is not None and (v[0] > 2 or (v[0] == 2 and (v[1] or 0) >= 12)))
    if needs_pw and not node["security_disabled"] and not node["demo_config_disabled"]:
        if node["password"] == "absent" and not (node["has_env_file"] or node["custom_config_mount"] or node["has_build"]):
            out.append("OpenSearch 2.12+ needs OPENSEARCH_INITIAL_ADMIN_PASSWORD for the demo configuration; none is set")
    if node["password"] in ("literal", "variable-with-default"):
        out.append("admin password is written in the file; read it from the environment or a secret instead")
    if not node["data_volume"]:
        out.append("no volume on /usr/share/opensearch/data: indices are lost when the container is removed")
    if not node["heap_mb"]:
        out.append("OPENSEARCH_JAVA_OPTS sets no heap size")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="oscompose")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check Compose files")
    c.add_argument("files", nargs="+")
    args = ap.parse_args(argv)
    worst = 0
    for name in args.files:
        r = parse(Path(name).read_text(errors="replace"))
        if not r["ok"]:
            print(f"{name}: could not parse ({r['error']})")
            worst = max(worst, 2)
            continue
        if not r["nodes"]:
            print(f"{name}: no opensearchproject/opensearch service")
            continue
        for node in r["nodes"]:
            msgs = findings(node)
            print(f"{name}: service {node['service']} ({node['image']})")
            for m in msgs or ["nothing to report"]:
                print(f"  - {m}")
            worst = max(worst, 1 if msgs else 0)
    return worst


if __name__ == "__main__":
    sys.exit(main())
