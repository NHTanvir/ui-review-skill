"""Work out which platforms a project ships to, from its project files."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .files import read, walk

CARDS = {"ios": "apple", "macos": "apple", "android": "material", "windows": "fluent", "web": "web"}
PLATFORMS = tuple(CARDS)
WEB_FILES = (".html", ".css", ".vue", ".svelte")


def _dependencies(text: str) -> set[str]:
    try:
        data = json.loads(text)
    except ValueError:
        return set()
    names: set[str] = set()
    for key in ("dependencies", "devDependencies", "peerDependencies"):
        if isinstance(data, dict) and isinstance(data.get(key), dict):
            names |= set(data[key])
    return names


def detect(root: Path) -> dict:
    """Return {"platforms": {name: [evidence, ...]}, "frameworks": [...]}."""
    found: dict[str, list[str]] = {}
    frameworks: set[str] = set()
    mobile_roots: list[Path] = []  # HTML inside a Flutter or React Native app does not make it a website
    swift_guess: list[str] = []

    def add(platform: str, path: Path, note: str = "") -> None:
        evidence = path.relative_to(root).as_posix() + (f" ({note})" if note else "")
        if evidence not in found.setdefault(platform, []):
            found[platform].append(evidence)

    for folder, dirs, files in walk(root):
        for name in files:
            path = folder / name
            if name == "pubspec.yaml" and re.search(r"^\s*sdk:\s*flutter\b", read(path), re.M):
                frameworks.add("flutter")
                mobile_roots.append(folder)
                for platform in [p for p in PLATFORMS if p in dirs] or ["ios", "android"]:
                    add(
                        platform,
                        path,
                        f"Flutter, {platform}/" if platform in dirs else "Flutter, no platform folders",
                    )
            elif name == "package.json":
                names = _dependencies(read(path))
                if "react-native" in names:
                    frameworks.add("react-native")
                    mobile_roots.append(folder)
                    for platform in [p for p in ("ios", "android") if p in dirs] or ["ios", "android"]:
                        add(platform, path, "React Native")
                    for platform in ("web", "windows", "macos"):
                        if f"react-native-{platform}" in names:
                            add(platform, path, f"react-native-{platform}")
                if "electron" in names:
                    frameworks.add("electron")
                    for platform in ("web", "windows", "macos"):
                        add(platform, path, "Electron")
            elif name in ("tauri.conf.json", "tauri.conf.json5", "Tauri.toml"):
                frameworks.add("tauri")
                for platform in ("web", "windows", "macos"):
                    add(platform, path, "Tauri")
            elif re.fullmatch(r"capacitor\.config\.(ts|js|json)", name):
                frameworks.add("capacitor")
                for platform in ("web", "ios", "android"):
                    add(platform, path, "Capacitor")
            elif name == "AndroidManifest.xml":
                add("android", path)
            elif name in ("project.pbxproj", "Package.swift"):
                text = read(path)
                if "IPHONEOS_DEPLOYMENT_TARGET" in text or re.search(r"\.iOS\(", text):
                    add("ios", path)
                if "MACOSX_DEPLOYMENT_TARGET" in text or re.search(r"\.macOS\(", text):
                    add("macos", path)
            elif name == "Package.appxmanifest":
                add("windows", path)
            elif name.endswith(".csproj"):
                _dotnet(read(path), path, add, frameworks)
            elif name.endswith(".swift") and not swift_guess:
                if re.search(r"^\s*import (SwiftUI|UIKit)\b", read(path), re.M):
                    swift_guess.append(path.relative_to(root).as_posix())
            elif name.endswith(WEB_FILES) and not any(folder.is_relative_to(top) for top in mobile_roots):
                if not found.get("web"):
                    add("web", path)
    if swift_guess and not {"ios", "macos"} & set(found):
        found["ios"] = [f"{swift_guess[0]} (imports SwiftUI or UIKit)"]
    return {"platforms": {p: found[p] for p in PLATFORMS if p in found}, "frameworks": sorted(frameworks)}


def _dotnet(text: str, path: Path, add, frameworks: set[str]) -> None:
    if re.search(r"<UseMaui>\s*true", text, re.I):
        frameworks.add("maui")
        for suffix, platform in (
            ("ios", "ios"),
            ("android", "android"),
            ("maccatalyst", "macos"),
            ("windows", "windows"),
        ):
            if re.search(rf"net\d+\.\d+-{suffix}", text):
                add(platform, path, "MAUI")
    elif re.search(r"<Use(WinUI|WPF|WindowsForms)>\s*true|Microsoft\.WindowsAppSDK", text, re.I):
        add("windows", path)
