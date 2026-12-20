from oscompose.parse import parse, port_binding, version_of

DOC = """
services:
  opensearch-node1:
    image: opensearchproject/opensearch:2.19.1
    environment:
      - discovery.type=single-node
      - DISABLE_SECURITY_PLUGIN=true
      - "OPENSEARCH_JAVA_OPTS=-Xms512m -Xmx1g"
    ulimits:
      memlock: {soft: -1, hard: -1}
    ports:
      - 9200:9200
      - "127.0.0.1:9600:9600"
    volumes:
      - data:/usr/share/opensearch/data
  dash:
    image: opensearchproject/opensearch-dashboards:2.17.0
"""


def test_basic():
    r = parse(DOC)
    assert r["ok"] and len(r["nodes"]) == 1 and len(r["dashboards"]) == 1
    n = r["nodes"][0]
    assert n["tag"] == {"kind": "pinned", "version": [2, 19, 1], "via_variable": False}
    assert n["security_disabled"] and n["single_node"] and n["memlock"] and n["data_volume"]
    assert n["heap_mb"] == 1024 and n["http_port"] == "all-interfaces" and n["password"] == "absent"
    assert r["dashboards"][0]["version"] == [2, 17, 0]


def test_password_kinds():
    def pw(line):
        return parse(f"services:\n  os:\n    image: opensearchproject/opensearch:latest\n    environment:\n      {line}\n")["nodes"][0]["password"]
    assert pw("OPENSEARCH_INITIAL_ADMIN_PASSWORD: Str0ng!Pass") == "literal"
    assert pw("OPENSEARCH_INITIAL_ADMIN_PASSWORD: ${OS_PW}") == "variable"
    assert pw("OPENSEARCH_INITIAL_ADMIN_PASSWORD: ${OS_PW:-Str0ng!Pass}") == "variable-with-default"
    assert pw("FOO: bar") == "absent"


def test_tags():
    assert version_of(None)["kind"] == "untagged"
    assert version_of("latest")["kind"] == "latest"
    assert version_of("2")["kind"] == "major-only"
    assert version_of("${OS_VERSION}")["kind"] == "variable"
    assert version_of("${OS_VERSION:-2.11.0}")["version"] == [2, 11, 0]
    assert version_of("2.11")["kind"] == "minor-only"


def test_ports():
    assert port_binding(["127.0.0.1:9200:9200"]) == "localhost"
    assert port_binding(["9200:9200"]) == "all-interfaces"
    assert port_binding(["9201:9200"]) == "all-interfaces"
    assert port_binding(["9200"]) == "none"
    assert port_binding([{"target": 9200, "published": 9200}]) == "all-interfaces"
    assert port_binding(["5601:5601"]) == "none"


def test_dashboards_not_counted_as_node():
    r = parse("services:\n  d:\n    image: opensearchproject/opensearch-dashboards:2.0.0\n")
    assert r["nodes"] == [] and len(r["dashboards"]) == 1


def test_bad_yaml():
    assert parse("services:\n\t- x: [")["ok"] is False
