#!/usr/bin/env python3
"""Install and launch temporary Minecraft dedicated servers."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".servers" / "cache"
USER_AGENT = "NoLostExperienceTestMatrix/1.0 (https://github.com/ganyuke/NoLostExperience)"
MOJANG = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
FABRIC = "https://meta.fabricmc.net/v2/versions"
PAPER = "https://fill.papermc.io/v3/projects/paper/versions"
FORGE_PROMOS = "https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json"
FORGE_MAVEN = "https://maven.minecraftforge.net/net/minecraftforge/forge"
NEOFORGE_MAVEN = "https://maven.neoforged.net/releases/net/neoforged/neoforge"
NEOFORGE_FORGE_MAVEN = "https://maven.neoforged.net/releases/net/neoforged/forge"
ADOPTIUM = "https://api.adoptium.net/v3/binary/latest/{major}/ga/linux/x64/jdk/hotspot/normal/eclipse"


def request(url):
    return urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=60)


def fetch_json(url):
    with request(url) as response:
        return json.load(response)


def fetch_bytes(url):
    with request(url) as response:
        return response.read()


def download(url, destination, checksum=None):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file() and destination.stat().st_size:
        if checksum is None or file_digest(destination, checksum[0]) == checksum[1]:
            return destination
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / destination.name
        with request(url) as response, staged.open("wb") as output:
            shutil.copyfileobj(response, output)
        if checksum and file_digest(staged, checksum[0]) != checksum[1]:
            raise ValueError(f"Checksum mismatch for {url}")
        staged.replace(destination)
    return destination


def file_digest(path, algorithm):
    with path.open("rb") as source:
        return hashlib.file_digest(source, algorithm).hexdigest()


def java_major(java):
    result = subprocess.run([str(java), "-version"], text=True, capture_output=True)
    text = result.stderr or result.stdout
    match = re.search(r'version "(\d+)(?:\.(\d+))?', text)
    if not match:
        raise ValueError(f"Could not read the Java version from {java}.")
    major = int(match.group(1))
    return int(match.group(2)) if major == 1 and match.group(2) else major


def cached_java(major):
    home = CACHE / "jdks" / str(major)
    java = home / "bin" / "java"
    return java if java.is_file() else None


def find_java(major):
    for candidate in (
        cached_java(major),
        Path(os.environ[f"JAVA{major}_HOME"]) / "bin" / "java" if os.environ.get(f"JAVA{major}_HOME") else None,
        Path("/tmp/nle-forge/jdks") / str(major) / "bin" / "java",
    ):
        if candidate and candidate.is_file() and java_major(candidate) == major:
            return candidate
    path_java = shutil.which("java")
    if path_java and java_major(path_java) == major:
        return Path(path_java)
    return None


def install_java(major):
    archive = CACHE / "jdks" / f"temurin-{major}.tar.gz"
    download(ADOPTIUM.format(major=major), archive)
    destination = CACHE / "jdks" / str(major)
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    with tarfile.open(archive) as tar:
        tar.extractall(destination, filter="data")
    homes = [path for path in destination.iterdir() if (path / "bin" / "java").is_file()]
    if len(homes) != 1:
        java = next(destination.rglob("bin/java"), None)
        if java is None:
            raise ValueError(f"Temurin {major} did not contain bin/java.")
        return java
    extracted = homes[0]
    for child in extracted.iterdir():
        child.replace(destination / child.name)
    extracted.rmdir()
    java = destination / "bin" / "java"
    if not java.is_file():
        raise ValueError(f"Temurin {major} did not install bin/java.")
    return java


def java_for(major):
    found = find_java(major)
    if found:
        return found
    try:
        return install_java(major)
    except (HTTPError, URLError, ValueError):
        if major == 16:
            fallback = find_java(17) or install_java(17)
            return fallback
        raise


def minecraft_release(version):
    entry = next((item for item in fetch_json(MOJANG)["versions"] if item["id"] == version), None)
    if entry is None:
        raise ValueError(f"Unknown Minecraft version {version}.")
    details = fetch_json(entry["url"])
    if "server" not in details["downloads"]:
        raise ValueError(f"Minecraft {version} has no dedicated server download.")
    return details


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def accept_eula(directory):
    (directory / "eula.txt").write_text("eula=true\n", encoding="utf-8")


def write_properties(directory, version, port):
    legacy_flat = version.startswith("1.8") or version.startswith("1.9") or version.startswith("1.10") or version.startswith("1.11") or version.startswith("1.12")
    (directory / "server.properties").write_text(
        "\n".join(
            [
                "online-mode=false",
                "server-ip=127.0.0.1",
                f"server-port={port}",
                f"level-type={'FLAT' if legacy_flat else 'flat'}",
                "spawn-protection=0",
                "max-players=1",
                "view-distance=3",
                "simulation-distance=3",
                "motd=loadcheck",
                "sync-chunk-writes=false",
                "enable-command-block=false",
                "",
            ]
        ),
        encoding="utf-8",
    )


def latest_numeric(versions, prefix):
    builds = []
    for version in versions:
        if not version or not version.startswith(prefix):
            continue
        match = re.fullmatch(r"(\d+)(?:-beta)?", version[len(prefix) :])
        if match:
            builds.append((int(match.group(1)), "-beta" not in version, version))
    if not builds:
        return None
    return max(builds)[2]


def forge_build(version):
    promos = fetch_json(FORGE_PROMOS)["promos"]
    chosen = promos.get(f"{version}-recommended") or promos.get(f"{version}-latest")
    if not chosen:
        raise ValueError(f"Forge has no build for Minecraft {version}.")
    return chosen


def neoforge_build(version):
    if version == "1.20.1":
        xml = fetch_bytes(f"{NEOFORGE_FORGE_MAVEN}/maven-metadata.xml")
        versions = [node.text for node in ElementTree.fromstring(xml).findall(".//version")]
        builds = [item for item in versions if item and item.startswith("1.20.1-")]
        if not builds:
            raise ValueError("NeoForge has no 1.20.1 build.")
        return "forge", builds[-1]
    legacy = re.fullmatch(r"1\.(\d+)(?:\.(\d+))?", version)
    modern = re.fullmatch(r"(\d+)\.(\d+)(?:\.(\d+))?", version)
    if legacy:
        prefix = f"{legacy.group(1)}.{legacy.group(2) or 0}."
    elif modern:
        prefix = f"{modern.group(1)}.{modern.group(2)}.{modern.group(3) or 0}."
    else:
        raise ValueError(f"NeoForge lookup requires a numbered Minecraft release. Got {version}.")
    xml = fetch_bytes(f"{NEOFORGE_MAVEN}/maven-metadata.xml")
    versions = [node.text for node in ElementTree.fromstring(xml).findall(".//version")]
    chosen = latest_numeric(versions, prefix)
    if chosen is None:
        raise ValueError(f"NeoForge has no server build for Minecraft {version}.")
    return "neoforge", chosen


def run_installer(java, installer, directory, log):
    with log.open("w", encoding="utf-8") as output:
        subprocess.run(
            [str(java), "-jar", str(installer), "--installServer"],
            cwd=directory,
            check=True,
            stdout=output,
            stderr=subprocess.STDOUT,
        )


def unix_args(directory):
    matches = sorted(directory.glob("libraries/**/unix_args.txt"))
    return matches[-1] if matches else None


def runnable_jar(directory, prefixes):
    jars = []
    for prefix in prefixes:
        jars.extend(directory.glob(f"{prefix}*.jar"))
    jars = [jar for jar in jars if "installer" not in jar.name]
    if not jars:
        return None
    return sorted(jars)[-1]


def install(platform, version, directory):
    directory.mkdir(parents=True, exist_ok=True)
    release = minecraft_release(version)
    major = release.get("javaVersion", {}).get("majorVersion", 8)
    java = java_for(major)
    downloads = CACHE / "downloads"
    log = directory / "install.log"

    if platform == "paper":
        builds = fetch_json(f"{PAPER}/{quote(version)}/builds")
        if not builds:
            raise ValueError(f"Paper has no server build for Minecraft {version}.")
        build = max(builds, key=lambda item: item["id"])
        artifact = build["downloads"]["server:default"]
        jar = downloads / f"paper-{version}-{build['id']}.jar"
        download(artifact["url"], jar, ("sha256", artifact["checksums"]["sha256"]))
        shutil.copy2(jar, directory / "server.jar")
        launch = ["-jar", "server.jar"]
    elif platform == "fabric":
        loaders = fetch_json(f"{FABRIC}/loader/{quote(version)}")
        if not loaders:
            raise ValueError(f"Fabric has no loader for Minecraft {version}.")
        loader = next((item for item in loaders if item["loader"]["stable"]), loaders[0])["loader"]["version"]
        installers = fetch_json(f"{FABRIC}/installer")
        installer = next((item for item in installers if item["stable"]), installers[0])["version"]
        jar = downloads / f"fabric-{version}-{loader}-{installer}.jar"
        download(f"{FABRIC}/loader/{quote(version)}/{quote(loader)}/{quote(installer)}/server/jar", jar)
        vanilla = release["downloads"]["server"]
        download(vanilla["url"], directory / "server.jar", ("sha1", vanilla["sha1"]))
        shutil.copy2(jar, directory / "fabric-server-launch.jar")
        launch = ["-jar", "fabric-server-launch.jar"]
    elif platform == "forge":
        build = forge_build(version)
        installer = downloads / f"forge-{version}-{build}-installer.jar"
        download(f"{FORGE_MAVEN}/{version}-{build}/forge-{version}-{build}-installer.jar", installer)
        run_installer(java, installer, directory, log)
        args = unix_args(directory)
        if args:
            launch = ["@user_jvm_args.txt", f"@{args.relative_to(directory)}"]
        else:
            jar = runnable_jar(directory, ("forge-",))
            if jar is None:
                raise ValueError(f"Forge {version} did not produce a server jar.")
            launch = ["-jar", jar.name]
    elif platform == "neoforge":
        kind, build = neoforge_build(version)
        if kind == "forge":
            installer = downloads / f"neoforge-{build}-installer.jar"
            download(f"{NEOFORGE_FORGE_MAVEN}/{build}/forge-{build}-installer.jar", installer)
        else:
            installer = downloads / f"neoforge-{build}-installer.jar"
            download(f"{NEOFORGE_MAVEN}/{build}/neoforge-{build}-installer.jar", installer)
        run_installer(java, installer, directory, log)
        args = unix_args(directory)
        if args is None:
            raise ValueError(f"NeoForge {version} did not produce unix_args.txt.")
        launch = ["@user_jvm_args.txt", f"@{args.relative_to(directory)}"]
    else:
        raise ValueError(f"Unknown platform {platform}.")

    (directory / "user_jvm_args.txt").write_text("-Xmx768M\n", encoding="utf-8")
    port = free_port()
    write_properties(directory, version, port)
    accept_eula(directory)
    return {"java": str(java), "args": launch, "port": port, "heap": "-Xmx768M"}


def launch_command(state):
    command = [state["java"]]
    if state["args"][0].startswith("@"):
        command.extend(state["args"])
    else:
        command.extend([state["heap"], *state["args"]])
    command.append("nogui")
    return command
