#!/usr/bin/env python3
"""Create a small Android 11 test device, suitable for software rendering."""

import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "infra/toolchains.lock.json").read_text())
name = LOCK["android_avd"]
device = Path(os.environ["ANDROID_AVD_HOME"]) / (name + ".avd")
config = device / "config.ini"
if config.exists():
    print(f"AVD already exists: {name}")
else:
    device.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "avdmanager", "create", "avd", "--name", name, "--package", LOCK["android_image"],
        "--device", "pixel_4", "--path", str(device),
    ], input="no\n", text=True, check=True)
    settings = {
        "hw.lcd.width": "480", "hw.lcd.height": "800", "hw.lcd.density": "160",
        "skin.name": "480x800", "skin.path": "480x800", "hw.keyboard": "yes",
        "hw.gpu.enabled": "yes", "hw.gpu.mode": "swiftshader",
    }
    lines = []
    for line in config.read_text().splitlines():
        key = line.split("=", 1)[0].strip()
        lines.append(key + "=" + settings.pop(key) if key in settings else line)
    lines.extend(key + "=" + value for key, value in settings.items())
    config.write_text("\n".join(lines) + "\n")
    print(f"Created AVD: {name} (480x800)")
