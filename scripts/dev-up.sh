#!/usr/bin/env bash
set -euo pipefail

build=0
while (($#)); do
  case "$1" in
    --build|-b)
      build=1
      shift
      ;;
    *)
      echo "Unknown argument: $1" >&2
      echo "Usage: ./scripts/dev-up.sh [--build]" >&2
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
  echo "Utworzono secrets/db_password.txt (lokalny sekret developerski)"
fi

args=(compose up -d)
if [[ "$build" -eq 1 ]]; then
  args+=(--build)
fi

docker "${args[@]}"
