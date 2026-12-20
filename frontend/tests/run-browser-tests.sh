#!/usr/bin/env bash
set -euo pipefail

browser=${BROWSER:-}
if [[ -z $browser ]]; then
  for candidate in google-chrome chromium chromium-browser; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" --version >/dev/null 2>&1; then
      browser=$(command -v "$candidate")
      break
    fi
  done
fi
if [[ -z $browser ]]; then
  echo "Install Chrome or Chromium, or set BROWSER, to run frontend browser tests." >&2
  exit 1
fi

test_directory=$(mktemp -d)
server_pid=
cleanup() {
  if [[ -n $server_pid ]]; then
    kill "$server_pid" >/dev/null 2>&1 || true
    wait "$server_pid" 2>/dev/null || true
  fi
  rm -rf "$test_directory"
}
trap cleanup EXIT

./node_modules/.bin/vite --host 127.0.0.1 --port 5173 --strictPort \
  >"$test_directory/vite.log" 2>&1 &
server_pid=$!

for attempt in {1..30}; do
  if curl --fail --silent http://127.0.0.1:5173/ >/dev/null 2>&1; then
    break
  fi
  if [[ $attempt == 30 ]] || ! kill -0 "$server_pid" 2>/dev/null; then
    echo "Vite did not become ready." >&2
    sed -n '1,160p' "$test_directory/vite.log" >&2
    exit 1
  fi
  sleep 1
done

for page in authentication create-task filter-status; do
  if ! dom=$(timeout 20 "$browser" \
    --headless=new \
    --no-sandbox \
    --disable-gpu \
    --user-data-dir="$test_directory/chrome-$page" \
    --virtual-time-budget=5000 \
    --dump-dom "http://127.0.0.1:5173/tests/$page.html" 2>&1); then
    echo "Browser failed while running $page.html:" >&2
    echo "$dom" >&2
    exit 1
  fi
  if [[ $dom != *'data-result="pass"'* ]]; then
    echo "Frontend browser test failed: $page.html" >&2
    echo "$dom" | sed -n '/id="test-result"/p' >&2
    exit 1
  fi
  echo "PASS: $page.html"
done
