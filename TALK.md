# Talk: OpenSearchCon Europe 2027 (Operating OpenSearch, Presentation 40 min)

## Title

DISABLE_SECURITY_PLUGIN=true: How 6,898 Public Compose Files Run OpenSearch

## Description (max 1,200 characters)

Most people meet OpenSearch through a docker-compose.yml copied from a README. We collected every public Compose file on GitHub that runs the opensearchproject/opensearch image (6,898 files in 6,693 repositories, December 2026) and parsed what they configure. 70% switch the security plugin off, and half of all files do that while publishing port 9200 on every host interface; 9% bind it to localhost. 86% are single-node. Pinned releases are a median of 2.5 years old, and the most common line is 2.11, the last before the admin password became mandatory in 2.12. Where a password is written in the file, one string appears in 228 files. 178 files keep security on with a 2.12+ or latest tag and set no password, so by the documented rule they no longer start. The talk covers the method, what copied defaults mean when a dev setup becomes a staging setup, and specific changes to the docs, the sample Compose file and the image that would make the easy path the safe one. The checker, oscompose, is open source.

## Benefits to the ecosystem

Measured evidence of where the getting-started path leads, a checker, and concrete doc and image changes.

## Additional resources

https://github.com/officialasishkumar/oscompose (code, tests and results; public before the event)

## Outline

1. Why Compose files: the first contact with OpenSearch, and what gets copied (4 min)
2. Method: code search by size bucket, 8,672 files, 7,404 distinct, parser and its tests, limits (6 min)
3. Security: 70% off; 51% off and published on all interfaces; what Docker's port publishing does to a host firewall (8 min)
4. Versions: latest vs pinned, 2.5-year median age, the 2.11 cliff and the 2.12 password rule; 178 files that no longer start (8 min)
5. Passwords in files: 936 distinct strings, one in 228 files, where they come from (4 min)
6. What to change: sample Compose file binding to 127.0.0.1, a dev profile that keeps security on, clearer failure message, oscompose check in CI (6 min)
7. Questions (4 min)
