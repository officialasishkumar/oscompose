# oscompose

How do public repositories run OpenSearch in Docker Compose? A census of 6,898 Compose files
(GitHub, 20 Dec 2026) and a small checker for your own.

```
pip install .
oscompose check docker-compose.yml
```

```
docker-compose.yml: service opensearch (opensearchproject/opensearch:2)
  - security plugin is disabled: no TLS, no authentication
  - image tag is not pinned (major-only); the node version changes on pull
  - admin password is written in the file; read it from the environment or a secret instead
```

Headline numbers ([results/RESULTS.md](results/RESULTS.md)): 70% of files disable the security plugin,
51% do so while publishing port 9200 on every host interface, 9% bind the port to localhost, and the
pinned release is a median of 2.5 years old.

Reproduce (needs `gh` logged in; about 25 minutes):

```
PYTHONPATH=src python3 -m oscompose.collect    # results/raw/index.jsonl + files/
gh api --paginate 'repos/opensearch-project/OpenSearch/releases?per_page=100' \
  --jq '.[] | select(.prerelease==false) | [.tag_name,.published_at[:10]] | @tsv' > results/releases.tsv
PYTHONPATH=src python3 -m oscompose.analyze    # results/summary.json
```

MIT licence.
