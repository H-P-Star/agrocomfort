#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=scripts/env.sh
source "$(dirname -- "${BASH_SOURCE[0]}")/env.sh"
acceleration=off
if [[ -r /dev/kvm && -w /dev/kvm ]]; then
  acceleration=on
fi
exec emulator -avd agrocomfort-api30 -port 5580 -no-window -no-audio \
  -no-snapshot -no-boot-anim -gpu swiftshader -accel "$acceleration" \
  -memory 2048 -cores 2 -camera-back none -camera-front none \
  -feature -Vulkan "$@"
