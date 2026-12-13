#!/usr/bin/env python3
"""Install the pinned Rust compiler and Linux/Windows GNU standard libraries."""

import concurrent.futures
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUST = json.loads((ROOT / "infra/toolchains.lock.json").read_text())["rust"]
RUSTUP = Path(os.environ["RUSTUP_HOME"])
DOWNLOADS = RUSTUP / "downloads"
DOWNLOADS.mkdir(parents=True, exist_ok=True)


def download(item, destination=None):
    destination = destination or DOWNLOADS / item["sha256"]
    if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest() == item["sha256"]:
        return
    subprocess.run([
        "aria2c", "--continue=true", "--auto-file-renaming=false", "--allow-overwrite=true",
        "--file-allocation=none", "--max-connection-per-server=4", "--split=4",
        "--min-split-size=4M", "--summary-interval=0", "--show-console-readout=false",
        "--console-log-level=warn", "--download-result=hide", "--retry-wait=3", "--max-tries=8",
        f"--checksum=sha-256={item['sha256']}", "--check-integrity=true",
        "--dir", str(destination.parent), "--out", destination.name, item["url"],
    ], check=True)
    if hashlib.sha256(destination.read_bytes()).hexdigest() != item["sha256"]:
        raise RuntimeError(f"Rust component checksum mismatch: {item['url']}")


if __name__ == "__main__":
    toolchain = RUSTUP / "toolchains" / (RUST["version"] + "-x86_64-unknown-linux-gnu")
    expected = {
        "cargo-x86_64-unknown-linux-gnu", "rustc-x86_64-unknown-linux-gnu",
        "rust-std-x86_64-unknown-linux-gnu", "rust-std-x86_64-pc-windows-gnu",
        "rustfmt-preview-x86_64-unknown-linux-gnu", "clippy-preview-x86_64-unknown-linux-gnu",
    }
    installed = toolchain / "lib/rustlib/components"
    if installed.exists() and expected <= set(installed.read_text().splitlines()):
        print(f"Rust {RUST['version']} with Linux/Windows targets is already installed.")
        raise SystemExit(0)
    init = ROOT / ".tools/bin/rustup-init"
    print(f"Preparing Rust {RUST['version']} components", flush=True)
    init_item = {"url": RUST["rustup_init_url"], "sha256": RUST["rustup_init_sha256"]}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(download, init_item, init)]
        futures.extend(pool.submit(download, item) for item in RUST["components"].values())
        for future in futures:
            future.result()
    if hashlib.sha256(init.read_bytes()).hexdigest() != RUST["rustup_init_sha256"]:
        raise RuntimeError("rustup-init checksum mismatch")
    init.chmod(0o755)
    subprocess.run([
        str(init), "-y", "--no-modify-path", "--profile", "minimal", "--default-toolchain", RUST["version"],
        "--component", "rustfmt,clippy", "--target", "x86_64-pc-windows-gnu",
    ], check=True)
