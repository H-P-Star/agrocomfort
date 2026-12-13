#!/usr/bin/env python3
"""Compile temporary probes and exercise local browser/Firebase tools.

All generated code and outputs live under the ignored .cache/smoke directory.
These are toolchain probes, not the AgroComfort application.
"""

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".cache/smoke"
WORK.mkdir(parents=True, exist_ok=True)
LOCK = json.loads((ROOT / "infra/toolchains.lock.json").read_text())
results = []
SELECTED = set(sys.argv[1:])


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n")


def run(label, args, cwd=ROOT, timeout=900):
    if SELECTED and label not in SELECTED:
        return True
    log = ROOT / ".cache/logs" / (label + ".log")
    print(f"Running {label}; log: {log}", flush=True)
    try:
        with log.open("w") as stream:
            process = subprocess.run(args, cwd=cwd, stdout=stream, stderr=subprocess.STDOUT, timeout=timeout, check=False)
        ok = process.returncode == 0
    except subprocess.TimeoutExpired:
        ok = False
    results.append({"name": label, "ok": ok, "log": str(log.relative_to(ROOT))})
    print(f"{'PASS' if ok else 'FAIL'} {label}", flush=True)
    if not ok:
        print(log.read_text()[-7000:])
    return ok


browser = WORK / "browser.cjs"
write(browser, r'''
const { chromium } = require('@playwright/test');
(async () => {
  const browser = await chromium.launch({headless: true, args: ['--no-sandbox']});
  try {
    const page = await browser.newPage();
    await page.setContent('<button id="probe">Проверка окружения</button><output id="result"></output><script>document.querySelector("button").onclick=()=>document.querySelector("output").textContent="Готово"</script>');
    await page.locator('#probe').click();
    if (await page.locator('#result').textContent() !== 'Готово') throw new Error('DOM interaction failed');
    console.log('Chromium launched; Russian text and click handling verified.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
''')
run("smoke-browser", ["node", str(browser)])

web = WORK / "web"
write(web / "index.html", '<!doctype html><html lang="ru"><meta charset="utf-8"><div id="probe"></div><script type="module" src="/main.ts"></script></html>')
write(web / "main.ts", 'const target = document.querySelector<HTMLElement>("#probe"); if (target) target.textContent = "Проверка окружения";')
write(web / "tsconfig.json", json.dumps({"compilerOptions": {"target": "ES2022", "module": "ESNext", "moduleResolution": "bundler", "strict": True, "noEmit": True, "skipLibCheck": True, "types": []}, "include": ["main.ts"]}))
run("smoke-typescript", ["tsc", "--project", str(web / "tsconfig.json")])
run("smoke-vite-build", ["vite", "build", str(web), "--outDir", str(web / "dist"), "--emptyOutDir"])

firebase_probe = WORK / "firebase.cjs"
write(firebase_probe, r'''
(async () => {
  const project = 'demo-agrocomfort';
  const auth = await fetch('http://127.0.0.1:19099/identitytoolkit.googleapis.com/v1/accounts:signUp?key=environment-probe', {
    method:'POST', headers:{'content-type':'application/json'},
    body:JSON.stringify({email:`probe-${Date.now()}@example.test`,password:'local-probe-password-123',returnSecureToken:true})
  });
  const user = await auth.json();
  if (!auth.ok || !user.localId || !user.idToken) throw new Error(JSON.stringify(user));
  const url=`http://127.0.0.1:18080/v1/projects/${project}/databases/(default)/documents/environmentProbe/probe`;
  const write = await fetch(url, {method:'PATCH',headers:{'content-type':'application/json','Authorization':'Bearer owner'},body:JSON.stringify({fields:{status:{stringValue:'ok'}}})});
  if (!write.ok) throw new Error(await write.text());
  const privileged = await fetch(url,{headers:{'Authorization':'Bearer owner'}});
  const document = await privileged.json();
  if (document.fields?.status?.stringValue !== 'ok') throw new Error('Firestore read/write probe failed');
  const anonymous = await fetch(url);
  if (anonymous.status !== 403) throw new Error(`Expected rules denial, got ${anonymous.status}`);
  const ui = await fetch('http://127.0.0.1:14000/');
  if (!ui.ok || !(await ui.text()).includes('<html')) throw new Error('Emulator UI is unavailable');
  console.log('Local Auth signup, Firestore read/write, deny-all rules, and Emulator UI verified.');
})().catch(error => { console.error(error); process.exitCode = 1; });
''')
run("smoke-firebase", ["firebase", "emulators:exec", "--project", "demo-agrocomfort", "--config",
                       str(ROOT / "infra/firebase/firebase.json"), "--only", "auth,firestore", "--ui",
                       shlex.join(["node", str(firebase_probe)])], timeout=300)

rust = WORK / "rust"
write(rust / "Cargo.toml", '[package]\nname = "agrocomfort-environment-probe"\nversion = "0.0.0"\nedition = "2024"')
write(rust / "src/main.rs", 'fn main() { println!("Rust environment probe OK"); }')
run("smoke-rust-linux", ["cargo", "run", "--offline"], cwd=rust)
run("smoke-rust-clippy", ["cargo", "clippy", "--offline", "--", "-D", "warnings"], cwd=rust)
run("smoke-rust-windows-cross-build", ["cargo", "build", "--offline", "--release", "--target", "x86_64-pc-windows-gnu"], cwd=rust)

android = WORK / "android"
android.mkdir(exist_ok=True)
versions = LOCK["android_build_probe"]
write(android / "settings.gradle.kts", '''
pluginManagement {
  repositories {
    google { content { includeGroupByRegex("com[.]android.*"); includeGroupByRegex("androidx.*"); includeGroupByRegex("com[.]google[.]testing.*") } }
    mavenCentral()
    gradlePluginPortal()
  }
}
dependencyResolutionManagement {
  repositories {
    google { content { includeGroupByRegex("com[.]android.*"); includeGroupByRegex("androidx.*"); includeGroupByRegex("com[.]google[.]testing.*") } }
    mavenCentral()
  }
}
rootProject.name = "EnvironmentProbe"
''')
write(android / "gradle.properties", '''
org.gradle.jvmargs=-Xmx2g -Dfile.encoding=UTF-8
org.gradle.workers.max=2
android.useAndroidX=true
kotlin.daemon.jvmargs=-Xmx1g
''')
write(android / "build.gradle.kts", '''
plugins {
  id("com.android.application") version "__AGP__"
  id("org.jetbrains.kotlin.android") version "__KOTLIN__"
  id("org.jetbrains.kotlin.plugin.compose") version "__KOTLIN__"
}
android {
  namespace = "dev.agrocomfort.environmentprobe"
  compileSdk = 36
  buildToolsVersion = "36.0.0"
  defaultConfig { applicationId = "dev.agrocomfort.environmentprobe"; minSdk = 26; targetSdk = 36; versionCode = 1; versionName = "0.0" }
  compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
  kotlinOptions { jvmTarget = "17" }
  buildFeatures { compose = true }
}
dependencies {
  implementation(platform("androidx.compose:compose-bom:2025.10.01"))
  implementation("androidx.compose.material3:material3")
  implementation("androidx.activity:activity-compose:1.11.0")
}
'''.replace("__AGP__", versions["agp"]).replace("__KOTLIN__", versions["kotlin"]))
write(android / "src/main/AndroidManifest.xml", '''
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
  <application android:theme="@android:style/Theme.Material.Light.NoActionBar" android:label="Environment probe">
    <activity android:name=".MainActivity" android:exported="true">
      <intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter>
    </activity>
  </application>
</manifest>
''')
write(android / "src/main/java/dev/agrocomfort/environmentprobe/MainActivity.kt", '''
package dev.agrocomfort.environmentprobe
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.material3.Text
class MainActivity : ComponentActivity() {
  override fun onCreate(savedInstanceState: Bundle?) {
    super.onCreate(savedInstanceState)
    setContent { Text("Проверка окружения") }
  }
}
''')
run("smoke-android-build", ["gradle", "--no-daemon", "--console=plain", "assembleDebug"], cwd=android, timeout=3600)
apks = sorted((android / "build/outputs/apk/debug").glob("*.apk"))
if apks:
    run("smoke-apk-signature", [str(Path(os.environ["ANDROID_HOME"]) / "build-tools/36.0.0/apksigner"), "verify", "--verbose", str(apks[0])])

report = ROOT / ".cache/reports" / ("smoke-partial.json" if SELECTED else "smoke.json")
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text(json.dumps(results, indent=2) + "\n")
print(f"Report: {report}")
sys.exit(0 if all(item["ok"] for item in results) else 1)
