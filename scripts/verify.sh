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
      echo "Usage: ./scripts/verify.sh [--no-build]" >&2
      exit 1
      ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

reset_args=()
if [[ "$no_build" -eq 1 ]]; then
  reset_args+=(--no-build)
fi

"${script_dir}/reset-lab.sh" "${reset_args[@]}"
"${script_dir}/smoke-tests.sh" --skip-reset
"${script_dir}/test-coverage.sh"

echo "Verification completed successfully."
