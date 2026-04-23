import random

HACKERS_NAMES = [
    "Crash Override",
    "Acid Burn",
    "Cereal Killer",
    "Lord Nikon",
    "Phantom Phreak",
    "The Plague",
    "Razor",
    "Blade",
]

# Unique color per agent — used in TUI and iTerm tab colors
AGENT_COLORS = {
    "Crash Override": "#4527a0",
    "Acid Burn": "#008080",
    "Cereal Killer": "#4169e1",
    "Lord Nikon": "#006b3c",
    "Phantom Phreak": "#d35400",
    "The Plague": "#f39c12",
    "Razor": "#707b7c",
    "Blade": "#a0522d",
}


class NamePool:
    def __init__(self) -> None:
        self.available: set[str] = set(HACKERS_NAMES)

    def take(self) -> str | None:
        if not self.available:
            return None
        name = random.choice(list(self.available))
        self.available.remove(name)
        return name

    def release(self, name: str) -> None:
        if name in HACKERS_NAMES:
            self.available.add(name)
