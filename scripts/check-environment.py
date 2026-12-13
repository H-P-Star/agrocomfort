#!/usr/bin/env python3
"""Check installed development tools without creating application code."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
checks = []


def command(label, args):
    try:
        result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, timeout=90, check=False)
        output = (result.stdout + result.stderr).strip()
        ok = result.returncode == 0
    except (OSError, subprocess.TimeoutExpired) as error:
        output, ok = str(error), False
    checks.append({"name": label, "ok": ok, "output": output})
    lines = output.splitlines()
    detail = next((line for line in lines if line.strip()), "no output")
    print(f"{'PASS' if ok else 'FAIL'} {label}: {detail}", flush=True)


for label, args in [
    ("Git", ["git", "--version"]),
    ("Node.js", ["node", "--version"]),
    ("npm", ["npm", "--version"]),
    ("Codex CLI", ["codex", "--version"]),
    ("Rust", ["rustc", "--version"]),
    ("Cargo", ["cargo", "--version"]),
    ("Rust Windows target", ["rustup", "target", "list", "--installed"]),
    ("Clippy", ["cargo", "clippy", "--version"]),
    ("rustfmt", ["rustfmt", "--version"]),
    ("MinGW Windows linker", ["x86_64-w64-mingw32-gcc", "--version"]),
    ("Java", ["java", "-version"]),
    ("Gradle", ["gradle", "--version"]),
    ("Android SDK Manager", ["sdkmanager", "--version"]),
    ("ADB", ["adb", "version"]),
    ("Android Emulator", ["emulator", "-version"]),
    ("Android AVD", ["emulator", "-list-avds"]),
    ("Firebase CLI", ["firebase", "--version"]),
    ("Playwright", ["playwright", "--version"]),
    ("TypeScript", ["tsc", "--version"]),
    ("Vite", ["vite", "--version"]),
    ("Vitest", ["vitest", "--version"]),
    ("Python", ["python", "--version"]),
    ("pytest", ["pytest", "--version"]),
    ("Ruff", ["ruff", "--version"]),
    ("SQLite", ["sqlite3", "--version"]),
    ("ShellCheck", ["shellcheck", "--version"]),
    ("Spec Kit", ["specify", "version"]),
]:
    command(label, args)

for label, relative in [
    ("Android API 36", ".tools/android-sdk/platforms/android-36/android.jar"),
    ("APK signer", ".tools/android-sdk/build-tools/36.0.0/apksigner"),
    ("Android 11 system image", ".tools/android-sdk/system-images/android-30/default/x86_64/system.img"),
    ("Spec Kit Codex skill", ".agents/skills/speckit-specify/SKILL.md"),
    ("Python environment", ".venv/bin/python"),
]:
    ok = (ROOT / relative).is_file()
    checks.append({"name": label, "ok": ok, "path": relative})
    print(f"{'PASS' if ok else 'FAIL'} {label}: {relative}", flush=True)

limits = {
    "android_acceleration": "available" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "software only; /dev/kvm unavailable",
    "windows_desktop_runtime": "requires Windows; this Linux host can cross-compile",
    "free_disk_gib": round(shutil.disk_usage(ROOT).free / 1024**3, 1),
}
report = ROOT / ".cache/reports/environment.json"
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text(json.dumps({"checks": checks, "limitations": limits}, ensure_ascii=False, indent=2) + "\n")
for key, value in limits.items():
    print(f"INFO {key}: {value}")
print(f"Report: {report}")
sys.exit(0 if all(check["ok"] for check in checks) else 1)
