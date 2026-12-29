"""``ui/package-lock.json`` stays off npm versions with known advisories.

Reads the committed lockfile; nothing is installed and nothing is fetched.
Raise a floor when a newer advisory lands; never lower one to pass.
"""

from __future__ import annotations

import json
from pathlib import Path

LOCK = Path(__file__).resolve().parent.parent / "ui" / "package-lock.json"

# Package -> first release with every published fix, in the major that is locked today.
# A copy in another major needs its own floor, so the check refuses it.
FLOORS = {
    "semver": (6, 3, 2),
}


def _locked_versions(lock: dict) -> dict[str, list[tuple[int, ...]]]:
    """Every locked copy of each package, nested copies included."""
    found: dict[str, list[tuple[int, ...]]] = {}
    for path, entry in lock["packages"].items():
        if path:
            name = path.split("node_modules/")[-1]
            if name in FLOORS:
                found.setdefault(name, []).append(tuple(int(p) for p in entry["version"].split(".")))
    return found


def _outdated(lock: dict) -> list[str]:
    return sorted(
        name
        for name, versions in _locked_versions(lock).items()
        if any(v[0] != FLOORS[name][0] or v < FLOORS[name] for v in versions)
    )


def test_committed_ui_lock_has_no_known_vulnerable_version():
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    assert set(_locked_versions(lock)) == set(FLOORS)
    assert _outdated(lock) == []


def test_checker_sees_nested_copies():
    lock = {
        "packages": {
            "": {"version": "0.0.0"},
            "node_modules/semver": {"version": "6.3.2"},
            "node_modules/@babel/core/node_modules/semver": {"version": "6.3.1"},
            "node_modules/vite": {"version": "6.4.6"},
        }
    }
    assert _outdated(lock) == ["semver"]
    assert _outdated({"packages": {"node_modules/semver": {"version": "7.5.1"}}}) == ["semver"]
