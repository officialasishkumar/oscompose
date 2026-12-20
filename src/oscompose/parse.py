"""Read one Compose file and describe every OpenSearch service in it."""
from __future__ import annotations

import re
from typing import Any

import yaml

OS_IMAGE = re.compile(r"(^|/)opensearchproject/opensearch(?![\w-])(?::(?P<tag>[^\s\"']+))?")
DASH_IMAGE = re.compile(r"(^|/)opensearchproject/opensearch-dashboards(?::(?P<tag>[^\s\"']+))?")
VAR = re.compile(r"\$\{?(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?::?[-?](?P<default>[^}]*))?\}?")
VERSION = re.compile(r"^(\d+)\.(\d+)(?:\.(\d+))?")
TRUE = {"true", "1", "yes", "on"}


def resolve(value: str) -> tuple[str, bool]:
    """Replace ${VAR:-default} with its default. Returns (text, had_variable_without_default)."""
    unresolved = False

    def sub(m: re.Match) -> str:
        nonlocal unresolved
        if m.group("default") is not None:
            return m.group("default")
        unresolved = True
        return ""

    return VAR.sub(sub, value), unresolved


def env_map(env: Any) -> dict[str, str]:
    out: dict[str, str] = {}
    if isinstance(env, dict):
        for k, v in env.items():
            out[str(k)] = "" if v is None else str(v)
    elif isinstance(env, list):
        for item in env:
            if isinstance(item, str):
                k, _, v = item.partition("=")
                out[k.strip()] = v.strip().strip("\"'")
            elif isinstance(item, dict):
                for k, v in item.items():
                    out[str(k)] = "" if v is None else str(v)
    return out


def truthy(v: str | None) -> bool:
    if v is None:
        return False
    text, _ = resolve(v)
    return text.strip().strip("\"'").lower() in TRUE


def version_of(tag: str | None) -> dict:
    """Classify an image tag: pinned version, 'latest', a major-only tag, or a bare variable."""
    if tag is None:
        return {"kind": "untagged", "version": None}
    text, unresolved = resolve(tag)
    text = text.strip()
    if not text:
        return {"kind": "variable", "version": None}
    if text == "latest":
        return {"kind": "latest", "version": None}
    m = VERSION.match(text)
    if m:
        major, minor, patch = int(m.group(1)), int(m.group(2)), m.group(3)
        return {"kind": "pinned" if patch is not None else "minor-only",
                "version": [major, minor, int(patch) if patch is not None else None],
                "via_variable": "$" in tag}
    if re.fullmatch(r"\d+", text):
        return {"kind": "major-only", "version": [int(text), None, None]}
    return {"kind": "other", "version": None, "text": text[:40]}


def port_binding(ports: Any, port: int = 9200) -> str:
    """'none', 'localhost' or 'all-interfaces' for the published HTTP port."""
    best = "none"
    for p in ports or []:
        if isinstance(p, dict):
            if str(p.get("target")) != str(port) or p.get("published") in (None, ""):
                continue
            host = str(p.get("host_ip", ""))
        else:
            text, _ = resolve(str(p))
            parts = text.split("/")[0].rsplit(":", 2)
            if parts[-1].split("-")[0] != str(port) or len(parts) == 1:
                continue
            host = parts[0] if len(parts) == 3 else ""
        if host in ("127.0.0.1", "localhost", "::1", "[::1]"):
            best = "localhost" if best == "none" else best
        else:
            best = "all-interfaces"
    return best


def describe(service: dict) -> dict:
    image = str(service.get("image", ""))
    m = OS_IMAGE.search(image)
    env = env_map(service.get("environment"))
    pw = env.get("OPENSEARCH_INITIAL_ADMIN_PASSWORD")
    if pw is None:
        password = "absent"
    else:
        text, unresolved = resolve(pw)
        if "$" in pw and (unresolved or not text):
            password = "variable"
        elif "$" in pw:
            password = "variable-with-default"
        elif text:
            password = "literal"
        else:
            password = "empty"
    opts = env.get("OPENSEARCH_JAVA_OPTS", "")
    heap = re.search(r"-Xmx(\d+)([mMgG])", opts)
    volumes = [str(v if isinstance(v, str) else (v or {}).get("target", "")) for v in service.get("volumes") or []]
    return {
        "image": image[:120],
        "tag": version_of(m.group("tag") if m else None),
        "security_disabled": truthy(env.get("DISABLE_SECURITY_PLUGIN")) or truthy(env.get("plugins.security.disabled")),
        "demo_config_disabled": truthy(env.get("DISABLE_INSTALL_DEMO_CONFIG")),
        "password": password,
        "password_literal": resolve(pw)[0] if password in ("literal", "variable-with-default") else None,
        "has_env_file": bool(service.get("env_file")),
        "single_node": resolve(env.get("discovery.type", ""))[0].strip() == "single-node",
        "http_port": port_binding(service.get("ports")),
        "heap_mb": (int(heap.group(1)) * (1024 if heap.group(2) in "gG" else 1)) if heap else None,
        "memlock": "memlock" in (service.get("ulimits") or {}),
        "data_volume": any("/usr/share/opensearch/data" in v for v in volumes),
        "custom_config_mount": any("opensearch.yml" in v or "/usr/share/opensearch/config" in v for v in volumes),
        "has_build": "build" in service,
    }


def parse(text: str) -> dict:
    """Return {'ok', 'nodes': [...], 'dashboards': [...]} for one Compose file."""
    try:
        doc = yaml.safe_load(text)
    except Exception as e:  # malformed YAML, templating, tabs
        return {"ok": False, "error": type(e).__name__, "nodes": [], "dashboards": []}
    if not isinstance(doc, dict):
        return {"ok": False, "error": "not-a-mapping", "nodes": [], "dashboards": []}
    services = doc.get("services") if isinstance(doc.get("services"), dict) else doc
    nodes, dashboards = [], []
    for name, svc in (services or {}).items():
        if not isinstance(svc, dict):
            continue
        image = str(svc.get("image", ""))
        if DASH_IMAGE.search(image):
            dashboards.append(version_of(DASH_IMAGE.search(image).group("tag")))
        elif OS_IMAGE.search(image):
            d = describe(svc)
            d["service"] = str(name)[:60]
            nodes.append(d)
    return {"ok": True, "nodes": nodes, "dashboards": dashboards}
