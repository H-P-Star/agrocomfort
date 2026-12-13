#!/usr/bin/env python3
"""Install the pinned Linux toolchains into this workspace, with hash checks."""

import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
LOCK = json.loads((ROOT / "infra/toolchains.lock.json").read_text())


def install(name):
    item = LOCK[name]
    destination = TOOLS / item["destination"]
    marker = destination / ".agrocomfort-version"
    if marker.exists() and marker.read_text().strip() == item["version"]:
        print(f"Already installed: {name} {item['version']}", flush=True)
        return
    if destination.exists():
        raise RuntimeError(f"Refusing to overwrite an existing toolchain: {destination}")
    archive = TOOLS / "downloads" / (name + Path(item["url"]).suffix)
    archive.parent.mkdir(parents=True, exist_ok=True)
    algorithm = next(key for key in ("sha256", "sha512", "sha1") if key in item)

    def verified():
        if not archive.is_file():
            return False
        digest = hashlib.new(algorithm)
        with archive.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest() == item[algorithm]

    if not verified():
        print(f"Downloading: {name} {item['version']}", flush=True)
        # aria2 can resume partial downloads and use parallel HTTP ranges.
        downloader = (
            ["aria2c", "--continue=true", "--auto-file-renaming=false", "--allow-overwrite=true",
             "--file-allocation=none", "--max-connection-per-server=8", "--split=8",
             "--min-split-size=4M", "--summary-interval=0", "--console-log-level=warn",
             "--dir", str(archive.parent), "--out", archive.name, item["url"]]
            if shutil.which("aria2c") else
            ["curl", "--fail", "--location", "--silent", "--show-error", "--retry", "3",
             "--connect-timeout", "30", "--max-time", "1800", "--output", str(archive), item["url"]]
        )
        subprocess.run(
            downloader,
            check=True,
        )
    if not verified():
        raise RuntimeError(f"Checksum mismatch: {archive}")
    temporary_root = ROOT / ".cache/tmp"
    temporary_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"install-{name}-", dir=temporary_root) as stage:
        stage = Path(stage)
        if item["kind"] == "zip":
            subprocess.run(["unzip", "-q", str(archive), "-d", str(stage)], check=True)
            payload = stage
            if item["strip_components"]:
                candidates = [p for p in stage.iterdir() if p.name != "__MACOSX"]
                if len(candidates) != 1 or not candidates[0].is_dir():
                    raise RuntimeError(f"Unexpected archive layout: {archive}")
                payload = candidates[0]
        elif item["kind"] == "binary":
            shutil.copyfile(archive, stage / item["executable"])
            (stage / item["executable"]).chmod(0o755)
            payload = stage
        else:
            subprocess.run(
                ["tar", "--no-same-owner", "-xf", str(archive), "-C", str(stage),
                 f"--strip-components={item['strip_components']}"], check=True,
            )
            payload = stage
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(payload), destination)
        if item.get("package_xml"):
            (destination / "package.xml").write_text(item["package_xml"])
        marker.write_text(item["version"] + "\n")
    print(f"Installed: {name} {item['version']}", flush=True)


if __name__ == "__main__":
    if os.uname().machine != "x86_64":
        raise SystemExit("The pinned toolchains target Linux x86_64.")
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(install, ("node", "jdk", "gradle", "android_cmdline", "android_cli")))
