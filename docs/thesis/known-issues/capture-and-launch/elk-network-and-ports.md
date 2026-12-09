# ELK network prerequisite, port remap, and load-run recovery

**Status:** Constraint

**Symptom (what breaks if violated):**
- ELK docker-compose fails to start if the external `nos3-core` (a.k.a.
  `nos3-draco-core`) network does not exist.
- After `make stop` / `make save-run` removes that network,
  `make load-run RUN=<x>` fails ELK bring-up with `network nos3-draco-core
  declared as external, but could not be found`; Kibana field-refresh then
  times out.
- Tools assuming default ports fail: Elasticsearch is host-published on 9202
  (not 9200) and Kibana on 5603 (not 5601). The Kibana MCP server defaults to
  127.0.0.1:5601 and ECONNREFUSEs unless pointed at 5603.

**Root cause:** ELK requires a pre-existing external Docker network and uses
remapped ports defined in `nos3/elk/.env` (`ES_PORT=9202`, `KIBANA_PORT=5603`,
`COMPOSE_PROJECT_NAME=nos3-draco`, `NETWORK_NAME=nos3-draco-core`). `make launch`
creates the network; `make stop`/`save-run` remove it. The remap exists so
this Setup-2 ELK can coexist with a Setup-1 ELK on the default ports.

**Fix (rules):**
- Ensure the network exists before ELK: `make launch` first, or
  `docker network create nos3-draco-core`.
- load-run recovery: `docker network create nos3-draco-core; cd nos3/elk &&
  docker compose up -d; docker restart nos3-draco-logstash`, then wait for ES
  (9202) + Kibana (5603) and run `python3 elk/refresh_index_pattern_fields.py`.
- Use ports 9202 / 5603 in all tooling; the Makefile's `ES_URL`/`KIBANA_URL`
  already honor `.env`.
- Re-indexing requires manually deleting old indices first:
  `curl -X DELETE "http://localhost:9202/nos3-telemetry-*"`. `make stop`
  auto-wipes `nos3-telemetry-*` by default (use `make stop KEEP_TLM=1` to
  preserve; `save-run` sets `KEEP_TLM=1`). Kibana saved objects in `.kibana_*`
  and `~/nos3_runs/*` archives are untouched.
</content>
