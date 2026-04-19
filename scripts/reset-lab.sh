#!/usr/bin/env bash
set -euo pipefail

no_build=0
while (($#)); do
  case "$1" in
    --no-build)
      no_build=1
      shift
      ;;
    *)
      echo "Unknown argument: $1" >&2
      echo "Usage: ./scripts/reset-lab.sh [--no-build]" >&2
      exit 1
      ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "${script_dir}/.." && pwd)"
cd "$repo_root"

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Utworzono plik .env na podstawie .env.example"
fi

mkdir -p secrets
if [[ ! -f secrets/db_password.txt ]]; then
  printf 'tp_pass' > secrets/db_password.txt
fi

docker compose down --volumes --remove-orphans

args=(compose up -d)
if [[ "$no_build" -eq 0 ]]; then
  args+=(--build)
fi
docker "${args[@]}"

deadline=$((SECONDS + 120))
ready=0
while ((SECONDS < deadline)); do
  if content="$(curl -fsS --max-time 4 http://127.0.0.1:8080/health 2>/dev/null)" && [[ "$content" == *'"status":"ok"'* ]]; then
    ready=1
    break
  fi
  sleep 2
done
if [[ "$ready" -ne 1 ]]; then
  echo "Application did not reach healthy state within timeout." >&2
  exit 1
fi

get_sql_lines() {
  local query="$1"
  docker compose exec -T db psql -U tp_user -d tp_lab -t -A -F "|" -c "$query" \
    | tr -d '\r' \
    | sed '/^[[:space:]]*$/d' \
    | sed 's/[[:space:]]*$//'
}

assert_exact_lines() {
  local actual="$1"
  local expected="$2"
  local label="$3"
  if [[ "$actual" != "$expected" ]]; then
    echo "Niezgodny stan danych dla ${label}. actual=${actual} expected=${expected}" >&2
    exit 1
  fi
}

expected_users=$'1|admin@tplab.local\n2|support@tplab.local\n3|user1@tplab.local\n4|user2@tplab.local'
actual_users="$(get_sql_lines "SELECT id,email FROM users ORDER BY id;")"
assert_exact_lines "$actual_users" "$expected_users" "users"

expected_tickets=$'1|3\n2|3\n3|4'
actual_tickets="$(get_sql_lines "SELECT id,owner_id FROM tickets ORDER BY id;")"
assert_exact_lines "$actual_tickets" "$expected_tickets" "tickets"

expected_zeros='0|0|0|0|0|0'
actual_zeros="$(get_sql_lines "SELECT (SELECT COUNT(*) FROM comments),(SELECT COUNT(*) FROM integration_logs),(SELECT COUNT(*) FROM import_jobs),(SELECT COUNT(*) FROM backup_jobs),(SELECT COUNT(*) FROM ticket_status_history),(SELECT COUNT(*) FROM audit_logs);")"
assert_exact_lines "$actual_zeros" "$expected_zeros" "volatile_tables"

echo "Reset completed. Environment state is deterministic."
