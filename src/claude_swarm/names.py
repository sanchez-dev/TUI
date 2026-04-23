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

# Unique color per agent — used in TUI only
AGENT_COLORS = {
    "Crash Override": "#58a6ff",
    "Acid Burn": "#3fb950",
    "Cereal Killer": "#d2a8ff",
    "Lord Nikon": "#f0883e",
    "Phantom Phreak": "#39d2c0",
    "The Plague": "#f85149",
    "Razor": "#fbbf24",
    "Blade": "#f472b6",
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
