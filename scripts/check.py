#!/usr/bin/env python3
"""Boot temporary servers and check that NoLostExperience loads."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

import server

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / ".servers" / "runs"
READY = ("Done (", 'For help, type "help"')
FAILED = (
    "Crash Report",
    "Failed to start the minecraft server",
    "Mod Loading has failed",
    "Mixin apply failed",
    "Failed to load plugin",
    "Error occurred while enabling NoLostExperience",
    "Invalid plugin.yml",
)


def newest_jar(pattern):
    matches = [
        path
        for path in ROOT.glob(pattern)
        if path.is_file() and not path.name.endswith("-dev.jar") and "sources" not in path.name
    ]
    if not matches:
        raise ValueError(f"No jar matched {pattern}. Run ./gradlew assemble first.")
    return max(matches, key=lambda path: path.stat().st_mtime)


def ensure_jars(entries):
    missing = [entry["jar"] for entry in entries if not list(ROOT.glob(entry["jar"]))]
    if missing:
        subprocess.run(["./gradlew", "assemble", "--console=plain"], cwd=ROOT, check=True)


def install_mod(directory, platform, jar):
    folder = directory / ("plugins" if platform == "paper" else "mods")
    folder.mkdir(exist_ok=True)
    shutil.copy2(jar, folder / jar.name)


def log_text(path):
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def failed_reason(text, returncode):
    for marker in FAILED:
        if marker in text:
            return marker
    if returncode not in (None, 0):
        return f"server exited with status {returncode}"
    return None


def wait_until_ready(process, log, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        text = log_text(log)
        reason = failed_reason(text, process.poll())
        if reason:
            return False, reason, text
        if any(marker in text for marker in READY):
            return True, None, text
        if process.poll() is not None:
            return False, f"server exited with status {process.returncode}", text
        time.sleep(0.25)
    return False, f"timed out after {timeout}s", log_text(log)


def stop_server(process):
    if process.poll() is not None:
        return
    try:
        process.communicate("stop\n", timeout=30)
    except (BrokenPipeError, subprocess.TimeoutExpired):
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def check_one(entry, timeout):
    platform = entry["platform"]
    version = entry["version"]
    jar = newest_jar(entry["jar"])
    directory = RUNS / f"{platform}-{version}"
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir(parents=True)
    started = time.monotonic()
    state = server.install(platform, version, directory)
    install_mod(directory, platform, jar)
    log = directory / "console.log"
    command = server.launch_command(state)
    output = log.open("w", encoding="utf-8")
    process = subprocess.Popen(
        command,
        cwd=directory,
        stdin=subprocess.PIPE,
        stdout=output,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        ready, reason, text = wait_until_ready(process, log, timeout)
        if ready:
            time.sleep(2)
            text = log_text(log)
            reason = failed_reason(text, process.poll())
            if reason is None and "nolostexperience" not in text.lower():
                reason = "mod name missing from the server log"
            ready = reason is None
    finally:
        stop_server(process)
        output.close()
    elapsed = time.monotonic() - started
    return {
        "platform": platform,
        "version": version,
        "ok": ready,
        "reason": reason,
        "seconds": elapsed,
        "log": log,
        "text": log_text(log),
    }


def load_matrix(path):
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{path} must contain a non-empty list.")
    return entries


def main():
    parser = argparse.ArgumentParser(description="Check that NoLostExperience loads on temporary servers.")
    parser.add_argument("--matrix", type=Path, default=Path(__file__).with_name("matrix.json"))
    parser.add_argument("--platform", action="append", help="limit to a platform, repeatable")
    parser.add_argument("--version", action="append", help="limit to a Minecraft version, repeatable")
    parser.add_argument("--timeout", type=int, default=240, help="seconds to wait for each server (default: 240)")
    args = parser.parse_args()

    entries = load_matrix(args.matrix)
    if args.platform:
        wanted = {item.lower() for item in args.platform}
        entries = [entry for entry in entries if entry["platform"] in wanted]
    if args.version:
        wanted = set(args.version)
        entries = [entry for entry in entries if entry["version"] in wanted]
    if not entries:
        parser.exit(1, "No matrix entries matched the filters.\n")

    try:
        ensure_jars(entries)
        results = []
        for entry in entries:
            label = f"{entry['platform']} {entry['version']}"
            print(f"Checking {label}...", flush=True)
            try:
                result = check_one(entry, args.timeout)
            except (OSError, ValueError, subprocess.CalledProcessError) as error:
                result = {
                    "platform": entry["platform"],
                    "version": entry["version"],
                    "ok": False,
                    "reason": str(error),
                    "seconds": 0,
                    "log": None,
                    "text": "",
                }
            status = "PASS" if result["ok"] else "FAIL"
            detail = "" if result["ok"] else f"  {result['reason']}"
            print(f"{status:4}  {label:22}  {result['seconds']:.0f}s{detail}", flush=True)
            if not result["ok"] and result["text"]:
                print("\n".join(result["text"].splitlines()[-20:]), flush=True)
            results.append(result)
    except KeyboardInterrupt:
        return 130

    failed = [result for result in results if not result["ok"]]
    print(f"{len(results) - len(failed)}/{len(results)} loaded", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
