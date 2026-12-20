#!/usr/bin/env bash
set -euo pipefail

image=${1:?Usage: bash tests/smoke_image.sh IMAGE [--bootstrap]}
mode=${2:-}
case "$mode" in
  ''|--bootstrap) ;;
  *) echo 'Usage: bash tests/smoke_image.sh IMAGE [--bootstrap]' >&2; exit 2 ;;
esac
auth_secret=smoke-only-auth-secret-key-with-at-least-32-characters
network=$(docker network create "workflow-tracker-smoke-$$-$RANDOM-$RANDOM")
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

bootstrap_env=()
bootstrap_hash=
if [[ $mode == --bootstrap ]]; then
  bootstrap_hash=$(printf '%s' 'smoke-only-user-password' | docker run --rm --interactive \
    --entrypoint python "$image" -c \
    'import sys; from backend.auth import hash_password; print(hash_password(sys.stdin.read()))')
  bootstrap_env=(--env BOOTSTRAP_USERNAME --env BOOTSTRAP_PASSWORD_HASH)
fi

app=$(BOOTSTRAP_USERNAME=smoke-user BOOTSTRAP_PASSWORD_HASH="$bootstrap_hash" \
  docker run --detach --network "$network" --publish 127.0.0.1::10000 \
  --env PORT=10000 \
  --env DATABASE_URL=postgresql://workflow:smoke-only-password@db:5432/workflow_tracker_smoke \
  --env AUTH_SECRET_KEY="$auth_secret" \
  "${bootstrap_env[@]}" \
  "$image")
unset bootstrap_hash
base_url="http://$(docker port "$app" 10000/tcp)"

curl --fail --silent --show-error --retry 24 --retry-all-errors --retry-delay 1 \
  --max-time 2 "$base_url/health" >/dev/null
if [[ -z $mode ]]; then
  printf '%s\n' 'smoke-only-user-password' | docker run --rm --interactive --network "$network" \
    --env DATABASE_URL=postgresql://workflow:smoke-only-password@db:5432/workflow_tracker_smoke \
    --env AUTH_SECRET_KEY="$auth_secret" \
    "$image" python -m backend.create_user smoke-user --password-stdin >/dev/null
fi
python3 - "$base_url" <<'PY'
import json
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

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

try:
    urlopen(f"{base_url}/tasks?status=pending", timeout=5)
except HTTPError as error:
    assert error.code == 401
    assert error.headers["WWW-Authenticate"] == "Bearer"
else:
    raise AssertionError("Anonymous task request should be rejected")

login = Request(
    f"{base_url}/auth/token",
    data=urlencode({"username": "smoke-user", "password": "smoke-only-user-password"}).encode(),
    headers={"Content-Type": "application/x-www-form-urlencoded"},
)
with urlopen(login, timeout=5) as response:
    token = json.load(response)["access_token"]

headers = {"Authorization": f"Bearer {token}"}
with urlopen(Request(f"{base_url}/auth/me", headers=headers), timeout=5) as response:
    user = json.load(response)
    assert user["username"] == "smoke-user"
    assert "password_hash" not in user

with urlopen(Request(f"{base_url}/tasks?status=pending", headers=headers), timeout=5) as response:
    assert json.load(response) == [], "Expected an empty, migrated smoke-test database"

print("Dashboard, login, and authenticated task API passed on PORT=10000")
PY
