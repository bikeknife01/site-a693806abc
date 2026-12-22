#!/usr/bin/env python3
"""Assemble the static Combat Interaction Explorer."""

from __future__ import annotations

import shutil
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[1]
DIST = PROJECT / "dist"
DATA = ROOT / "projects" / "game-data-encyclopedia" / "public" / "data" / "encyclopedia.json"
PROFILE_MODULE = ROOT / "projects" / "shared-data-foundation" / "src" / "profile" / "player-profile.mjs"
PROFILE_STYLES = ROOT / "projects" / "shared-data-foundation" / "src" / "profile" / "player-profile.css"


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(PROJECT / "src", DIST)
    shutil.copy2(PROFILE_MODULE, DIST / "player-profile.mjs")
    shutil.copy2(PROFILE_STYLES, DIST / "player-profile.css")
    (DIST / "data").mkdir()
    shutil.copy2(DATA, DIST / "data" / DATA.name)
    shutil.copy2(ROOT / "data" / "commanders.json", DIST / "data")
    shutil.copy2(ROOT / "projects" / "shared-data-foundation" / "src" / "commanders.mjs", DIST)
    shutil.copy2(ROOT / "data" / "dragon_ability_catalog.json", DIST / "data")
    shutil.copy2(ROOT / "projects" / "shared-data-foundation" / "src" / "client-abilities.mjs", DIST)
    shutil.copy2(ROOT / "projects/counter-picking-assistant/src/engine.mjs", DIST / "counter-engine.mjs")
    (DIST / ".nojekyll").touch()
    print(f"built {DIST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
