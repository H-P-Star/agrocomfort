#!/usr/bin/env bash
# Recreate the development environment. Does not generate the application.
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"
mkdir -p .tools/bin .tools/downloads .cache/logs .cache/tmp .cache/android/avd

if [[ "${1:-}" != "--skip-system-packages" ]]; then
  if [[ "$EUID" != 0 ]]; then
    echo "Run as root for system packages, or use --skip-system-packages after installing them."
    exit 1
  fi
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates curl wget git unzip zip xz-utils aria2 jq sqlite3 shellcheck ripgrep \
    build-essential pkg-config cmake ninja-build python3 python3-venv \
    gcc-mingw-w64-x86-64-posix g++-mingw-w64-x86-64-posix \
    xvfb xauth libxcb-cursor0 libxkbcommon-x11-0 libpulse0 libnss3 libgl1 \
    libegl1 libasound2t64 libdbus-1-3 libxcomposite1 libxdamage1 libxrandr2 \
    libgbm1 libatk-bridge2.0-0 libgtk-3-0t64 libicu74 libgssapi-krb5-2 libssl3t64
fi

python3 scripts/install-toolchains.py
source scripts/env.sh
ln -sfn "$project_root/scripts/android-cli.sh" .tools/bin/android-cli

# uv is a development tool; keep its installation local if absent.
if ! command -v uv >/dev/null 2>&1; then
  curl --proto '=https' --tlsv1.2 -fsSL https://astral.sh/uv/install.sh -o .cache/tmp/install-uv.sh
  UV_INSTALL_DIR="$project_root/.tools/bin" UV_NO_MODIFY_PATH=1 bash .cache/tmp/install-uv.sh
fi

if [[ ! -x .venv/bin/python ]]; then
  uv venv --python /usr/bin/python3 .venv
fi
uv pip sync --python .venv/bin/python infra/requirements-dev.lock

if [[ -f package-lock.json ]]; then
  npm ci
else
  npm install
fi
playwright install chromium --only-shell

if ! command -v codex >/dev/null 2>&1; then
  codex_version="$(python3 -c 'import json; print(json.load(open("infra/toolchains.lock.json"))["codex_cli"])')"
  npm install --prefix .tools/codex --no-save --package-lock=false "@openai/codex@$codex_version"
  ln -sfn "$project_root/.tools/codex/node_modules/.bin/codex" .tools/bin/codex
fi

spec_ref="$(python3 -c 'import json; d=json.load(open("infra/toolchains.lock.json")); print(d.get("spec_kit_commit", d["spec_kit_tag"]))')"
uv tool install --python /usr/bin/python3 --from "git+https://github.com/github/spec-kit.git@$spec_ref" specify-cli
if [[ ! -f .specify/integration.json ]]; then
  specify init --here --force --non-interactive --integration codex --script sh
fi

python3 scripts/install-android.py
python3 - <<'PY'
import subprocess
subprocess.run(["sdkmanager", "--licenses"], input="y\n" * 100, text=True, check=True)
PY
python3 scripts/create-avd.py

python3 scripts/install-rust.py
firebase setup:emulators:firestore
python3 scripts/check-environment.py
