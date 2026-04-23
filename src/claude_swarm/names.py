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
