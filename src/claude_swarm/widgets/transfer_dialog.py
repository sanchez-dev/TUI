from textual.widget import Widget
from textual.message import Message
from rich.text import Text
from claude_swarm.models import Agent

class TransferDialog(Widget):
    """Transfer mode selection: auto, manual, both."""

    DEFAULT_CSS = """
    TransferDialog {
        width: 45;
        height: auto;
        layer: overlay;
        padding: 1;
    }
    """

    class ModeSelected(Message):
        def __init__(self, mode: str, source: Agent, target: Agent) -> None:
            super().__init__()
            self.mode = mode
            self.source = source
            self.target = target

    MODES = [
        ("auto", "[a] Auto-summary", "AI-generated briefing of recent activity"),
        ("manual", "[m] Manual selection", "Select text from agent's terminal output"),
        ("both", "[b] Both", "Auto-summary + your manual additions"),
    ]

    def __init__(self, source: Agent, target: Agent, **kwargs) -> None:
        super().__init__(**kwargs)
        self.source = source
        self.target = target
        self.selected_idx = 0

    def render(self) -> Text:
        text = Text()
        text.append(f"Transfer: {self.source.name} → {self.target.name}\n\n", style="bold")
        for i, (key, label, desc) in enumerate(self.MODES):
            prefix = "▸ " if i == self.selected_idx else "  "
            style = "bold green" if i == self.selected_idx else "dim"
            text.append(f"{prefix}{label}\n", style=style)
            text.append(f"    {desc}\n", style="dim")
        text.append("\n[esc] Cancel", style="dim")
        return text

    def move_up(self) -> None:
        self.selected_idx = max(0, self.selected_idx - 1)

    def move_down(self) -> None:
        self.selected_idx = min(len(self.MODES) - 1, self.selected_idx + 1)

    def select(self) -> "ModeSelected":
        mode = self.MODES[self.selected_idx][0]
        return self.ModeSelected(mode, self.source, self.target)
