# Results (snapshot 20 Dec 2026)

Source: GitHub code search for Compose files (`filename:compose`, `.yml`/`.yaml`) that mention
`opensearchproject/opensearch`. 8,672 files in 6,693 repositories; 7,404 distinct by content.
6,898 parse as YAML and define at least one OpenSearch node service (121 do not parse, 385 only
mention the image in a comment, a build or the Dashboards image). All percentages are of 6,898.

| | files | share |
|---|---:|---:|
| Security plugin disabled (`DISABLE_SECURITY_PLUGIN` or `plugins.security.disabled`) | 4,823 | 69.9% |
| Port 9200 published on every host interface | 4,843 | 70.2% |
| Port 9200 bound to localhost | 591 | 8.6% |
| Port 9200 not published | 1,464 | 21.2% |
| Security off **and** 9200 on every interface | 3,519 | 51.0% |
| Single node (`discovery.type=single-node`) | 5,938 | 86.1% |
| More than one node service | 620 | 9.0% |
| Data volume mounted | 5,417 | 78.5% |
| Heap size set | 5,316 | 77.1% |
| memlock ulimit set | 4,257 | 61.7% |
| Runs OpenSearch Dashboards too | 2,900 | 42.0% |

Image tags: pinned to a patch release 4,903 (71.1%), `latest` 1,202 (17.4%), major only 576 (8.4%),
variable without default 129, untagged 59. By major: 1.x 270, 2.x 4,070, 3.x 1,144.
Most common minor lines: 2.11 (939), 2.19 (858), 2.17 (376), 2.13 (303).
For the 4,681 files pinned to a published release, the pinned release is a median of 908 days old
(quartiles 488 and 1,161); 3,023 (65%) pin a release more than two years old; 1,670 (36%) have a
newer patch in the same minor line.

Admin password (`OPENSEARCH_INITIAL_ADMIN_PASSWORD`, required for the demo configuration since 2.12):
absent 4,406 (63.9%), written in the file 1,837 (26.6%; 1,159 literal, 678 as a `${VAR:-default}`),
variable only 651 (9.4%). The 1,837 written passwords are 936 distinct strings; one string is in
228 files and the five most common cover 477. 53 files set `admin`, which 2.12+ rejects.

1,510 files keep security on with a 2.12+ or floating tag and the demo configuration enabled. 178 of
them set no admin password and have no env_file, config mount or build (153 use `latest` or no tag),
so by the documented behaviour the node does not start.

Dashboards: of 1,663 files where both images carry a version, 24 pin different minor versions.

Limits: public GitHub only, as indexed by code search on the snapshot day; forks are not indexed;
one file is one data point whatever the repository's size; a Compose file says how a project starts
OpenSearch for development or demos, not how it runs in production; the "does not start" count comes
from the documented rule and file contents, not from running the containers.
