#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "${script_dir}/.." && pwd)"
cd "$repo_root"

docker compose exec -T web pytest --cov=app --cov=auth_state --cov=db --cov=settings --cov=routes --cov-report=term-missing
