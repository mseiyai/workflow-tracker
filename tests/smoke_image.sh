#!/usr/bin/env bash
set -euo pipefail

image=${1:?Usage: bash tests/smoke_image.sh IMAGE}
network=$(docker network create "workflow-tracker-smoke-$$")
database=
app=

cleanup() {
  if [[ -n $app ]]; then
    if [[ $1 != 0 ]]; then docker logs "$app" >&2 || true; fi
    docker stop "$app" >/dev/null || true
    docker rm "$app" >/dev/null || true
  fi
  if [[ -n $database ]]; then docker stop "$database" >/dev/null || true; fi
  docker network rm "$network" >/dev/null
}
trap 'cleanup "$?"' EXIT

# Normal app startup refuses the _test databases used by the integration suite.
database=$(docker run --detach --rm --network "$network" --network-alias db \
  --tmpfs /var/lib/postgresql/data \
  --env POSTGRES_USER=workflow --env POSTGRES_PASSWORD=smoke-only-password \
  --env POSTGRES_DB=workflow_tracker_smoke postgres:17-alpine)
for attempt in {1..30}; do
  if docker exec "$database" pg_isready -q -h 127.0.0.1 -U workflow -d workflow_tracker_smoke; then
    break
  fi
  if [[ $attempt == 30 ]]; then
    docker logs "$database" >&2
    exit 1
  fi
  sleep 1
done

app=$(docker run --detach --network "$network" --publish 127.0.0.1::10000 \
  --env PORT=10000 \
  --env DATABASE_URL=postgresql://workflow:smoke-only-password@db:5432/workflow_tracker_smoke \
  "$image")
base_url="http://$(docker port "$app" 10000/tcp)"

curl --fail --silent --show-error --retry 24 --retry-all-errors --retry-delay 1 \
  --max-time 2 "$base_url/health" >/dev/null
python3 - "$base_url" <<'PY'
import json
import re
import sys
from urllib.request import urlopen

base_url = sys.argv[1]
with urlopen(f"{base_url}/", timeout=5) as response:
    assert response.headers.get_content_type() == "text/html"
    html = response.read().decode()
    assert "<title>Workflow Tracker</title>" in html
    script = re.search(r'<script\b[^>]*\bsrc="(/assets/[^"]+\.js)"', html)
    assert script, "Dashboard HTML does not reference a compiled script"

with urlopen(base_url + script[1], timeout=5) as response:
    assert response.headers.get_content_type() in {"text/javascript", "application/javascript"}
    assert response.read(), "Compiled script is empty"

with urlopen(f"{base_url}/tasks?status=pending", timeout=5) as response:
    assert json.load(response) == [], "Expected an empty, migrated smoke-test database"

print("Dashboard, compiled script, and task API passed on PORT=10000")
PY
