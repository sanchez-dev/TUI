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
    "Crash Override": "#B388FF",   # Lavender
    "Acid Burn": "#64FFDA",        # Mint
    "Cereal Killer": "#82B1FF",    # Sky blue
    "Lord Nikon": "#69F0AE",       # Light green
    "Phantom Phreak": "#FF8A65",   # Coral
    "The Plague": "#FFD54F",       # Gold
    "Razor": "#B0BEC5",            # Silver
    "Blade": "#F48FB1",            # Rose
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
