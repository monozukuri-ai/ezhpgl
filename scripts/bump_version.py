#!/usr/bin/env python3
"""Set the release version in Cargo.toml and Cargo.lock (Python 3.11+, packaging).

    python scripts/bump_version.py 0.1.2

The Cargo workspace version is authoritative, and a release needs it to agree
in three places: the workspace package version, the version of the workspace
dependency on ezhpgl-core, and the two workspace packages in Cargo.lock. The
script sets the first two, refreshes the lock file and runs the release check
that CI and the release workflow run for the tag. Running it again changes
nothing. It never commits, tags or publishes.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

from check_release import release_version
from packaging.version import InvalidVersion, Version

ROOT = Path(__file__).resolve().parents[1]
FIELDS = (
    (
        "workspace.package.version",
        re.compile(r'(\[workspace\.package\]\n(?:(?!\[)[^\n]*\n)*?version = )"[^"]*"'),
    ),
    (
        "the version of the ezhpgl-core workspace dependency",
        re.compile(r'(\nezhpgl-core = \{[^}\n]*\bversion = )"[^"]*"'),
    ),
)


def set_versions(manifest: str, version: str) -> str:
    """Return the workspace manifest with both version fields set."""
    for field, pattern in FIELDS:
        manifest, count = pattern.subn(lambda match: f'{match[1]}"{version}"', manifest)
        if count != 1:
            raise ValueError(f"Expected {field} once in Cargo.toml")
    return manifest


def refresh_lock(root: Path) -> None:
    """Record the workspace packages' new version in Cargo.lock; other entries stay."""
    command = ["cargo", "update", "--workspace"]
    if subprocess.run([*command, "--offline"], cwd=root).returncode != 0:
        subprocess.run(command, cwd=root, check=True)


def bump_version(version: str, root: Path = ROOT) -> Version:
    try:
        Version(version)
    except InvalidVersion as error:
        raise ValueError(f"Not a release version: {version}") from error
    manifest = root / "Cargo.toml"
    manifest.write_text(
        set_versions(manifest.read_text(encoding="utf-8"), version), encoding="utf-8"
    )
    refresh_lock(root)
    return release_version(root)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version", help="Cargo version, e.g. 0.1.2 or 0.2.0-alpha.1")
    args = parser.parse_args()
    try:
        version = bump_version(args.version)
    except ValueError as error:
        parser.error(str(error))
    print(f"Cargo {args.version}; Python {version}; release tag v{version}")


if __name__ == "__main__":
    main()
