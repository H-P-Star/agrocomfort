#!/usr/bin/env bash
set -euo pipefail
project_root="$(cd -- "$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")/.." && pwd)"
exec "$project_root/.tools/android-cli/android-cli" --no-metrics "$@"
