#!/usr/bin/env bash
# Source this file: source scripts/env.sh
AGROCOMFORT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export AGROCOMFORT_ROOT
export TMPDIR="$AGROCOMFORT_ROOT/.cache/tmp"
export JAVA_HOME="$AGROCOMFORT_ROOT/.tools/jdk"
export ANDROID_HOME="$AGROCOMFORT_ROOT/.tools/android-sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_USER_HOME="$AGROCOMFORT_ROOT/.cache/android"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
export ANDROID_CLI_BIN="$AGROCOMFORT_ROOT/scripts/android-cli.sh"
export GRADLE_USER_HOME="$AGROCOMFORT_ROOT/.cache/gradle"
export UV_CACHE_DIR="$AGROCOMFORT_ROOT/.cache/uv"
export UV_TOOL_DIR="$AGROCOMFORT_ROOT/.tools/uv-tools"
export UV_TOOL_BIN_DIR="$AGROCOMFORT_ROOT/.tools/bin"
export npm_config_cache="$AGROCOMFORT_ROOT/.cache/npm"
export FIREBASE_EMULATORS_PATH="$AGROCOMFORT_ROOT/.cache/firebase/emulators"
export FIREBASE_CLI_DISABLE_UPDATE_CHECK=true
export PLAYWRIGHT_BROWSERS_PATH="$AGROCOMFORT_ROOT/.cache/playwright"
export RUSTUP_HOME="$AGROCOMFORT_ROOT/.tools/rustup"
export CARGO_HOME="$AGROCOMFORT_ROOT/.tools/cargo"
export PATH="$AGROCOMFORT_ROOT/.tools/node/bin:$CARGO_HOME/bin:$AGROCOMFORT_ROOT/.tools/bin:$JAVA_HOME/bin:$AGROCOMFORT_ROOT/.tools/gradle/bin:$AGROCOMFORT_ROOT/.tools/android-cli:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$AGROCOMFORT_ROOT/.venv/bin:$AGROCOMFORT_ROOT/node_modules/.bin:$PATH"
