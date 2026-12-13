#!/usr/bin/env python3
"""Install pinned official Android SDK archives, using parallel HTTP downloads."""

import concurrent.futures
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "infra/toolchains.lock.json").read_text())
SDK = ROOT / ".tools/android-sdk"


def install(item):
    destination = SDK.joinpath(*item["name"].split(";"))
    marker = destination / ".agrocomfort-version"
    if marker.is_file() and marker.read_text().strip() == item["version"]:
        print(f"Already installed: {item['name']} {item['version']}", flush=True)
        return
    if destination.exists():
        raise RuntimeError(f"Refusing to overwrite an existing SDK package: {destination}")
    archive = ROOT / ".tools/downloads" / (item["name"].replace(";", "-") + ".zip")
    print(f"Downloading Android package: {item['name']} ({item['size'] // 1024**2} MiB)", flush=True)
    subprocess.run([
        "aria2c", "--continue=true", "--auto-file-renaming=false", "--allow-overwrite=true",
        "--file-allocation=none", "--max-connection-per-server=4", "--split=8",
        "--min-split-size=4M", "--summary-interval=0", "--show-console-readout=false",
        "--console-log-level=warn", "--download-result=hide", "--retry-wait=3", "--max-tries=8",
        "--check-integrity=true", f"--checksum=sha-1={item['sha1']}",
        "--dir", str(archive.parent), "--out", archive.name, item["url"], *item.get("mirrors", []),
    ], check=True)
    digest = hashlib.sha1()
    with archive.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != item["sha1"]:
        raise RuntimeError(f"Android package checksum mismatch: {archive}")
    with tempfile.TemporaryDirectory(prefix="android-package-", dir=ROOT / ".cache/tmp") as stage:
        stage = Path(stage)
        subprocess.run(["unzip", "-q", str(archive), "-d", str(stage)], check=True)
        payloads = [p for p in stage.iterdir() if p.name != "__MACOSX"]
        if len(payloads) != 1 or not payloads[0].is_dir():
            raise RuntimeError(f"Unexpected Android package layout: {archive}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(payloads[0]), destination)
    (destination / "package.xml").write_text(item["package_xml"] + "\n")
    marker.write_text(item["version"] + "\n")
    print(f"Installed Android package: {item['name']} {item['version']}", flush=True)


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(install, LOCK["android_archives"]))
