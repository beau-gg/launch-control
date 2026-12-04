"""Mission naming: every build gets a deterministic, slightly silly codename.

The same commit always produces the same mission, so a re-run of a pipeline
shows the same name and patch, and the audience can follow one mission from
"PR opened" to "liftoff" (or "scrubbed").
"""

from __future__ import annotations

import hashlib
import os
import subprocess
from dataclasses import dataclass

ADJECTIVES = [
    "Sleepy", "Caffeinated", "Turbo", "Bashful", "Cosmic", "Wobbly", "Stealthy",
    "Grumpy", "Sparkly", "Reckless", "Polite", "Supersonic", "Fuzzy", "Stubborn",
    "Glorious", "Sneaky", "Majestic", "Nervous", "Radiant", "Unflappable",
]

NOUNS = [
    "Walrus", "Pancake", "Comet", "Otter", "Meatball", "Narwhal", "Toaster",
    "Badger", "Nebula", "Pickle", "Yeti", "Taco", "Penguin", "Quasar",
    "Hedgehog", "Burrito", "Moose", "Pulsar", "Llama", "Waffle",
]

# Patch colour schemes: (background, ring, accent).
PALETTES = [
    ("#0b1d3a", "#f2a900", "#ff5a36"),
    ("#13203f", "#7fdbff", "#ff4f81"),
    ("#1b1b2f", "#e43f5a", "#f9d342"),
    ("#0f2e2e", "#4ecca3", "#eeeeee"),
    ("#2d0b3a", "#c86bfa", "#ffd166"),
    ("#102a43", "#9fb3c8", "#f0b429"),
]


@dataclass(frozen=True)
class Mission:
    seed: str
    name: str
    number: int
    palette: tuple[str, str, str]

    @property
    def callsign(self) -> str:
        return f"LC-{self.number:03d}"

    @property
    def short_seed(self) -> str:
        return self.seed[:7]


def mission_for(seed: str) -> Mission:
    """Build the mission for a seed (normally a commit SHA)."""
    digest = hashlib.sha256(seed.encode()).digest()
    adjective = ADJECTIVES[digest[0] % len(ADJECTIVES)]
    noun = NOUNS[digest[1] % len(NOUNS)]
    number = int.from_bytes(digest[2:4], "big") % 1000
    palette = PALETTES[digest[4] % len(PALETTES)]
    return Mission(seed=seed, name=f"Operation {adjective} {noun}", number=number, palette=palette)


def current_seed() -> str:
    """The commit being built: GITHUB_SHA in Actions, else local HEAD, else a fixed value."""
    sha = os.environ.get("GITHUB_SHA", "").strip()
    if sha:
        return sha
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "local-dev-build"
