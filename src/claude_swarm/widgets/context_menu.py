from textual.widget import Widget
from textual.message import Message
from rich.text import Text
from claude_swarm.models import Agent

class ContextMenu(Widget):
    """Keyboard-driven context menu for agent actions."""

    DEFAULT_CSS = """
    ContextMenu {
        width: 30;
        height: auto;
        layer: overlay;
        padding: 0 1;
    }
    """

    class ActionSelected(Message):
        def __init__(self, action: str, agent: Agent, target: Agent | None = None) -> None:
            super().__init__()
            self.action = action
            self.agent = agent
            self.target = target

    ACTIONS = [
        ("transfer", "Transfer context →"),
        ("focus", "Focus in iTerm"),
        ("role", "Edit role"),
        ("summary", "View summary"),
        ("stop", "Stop agent"),
    ]

    def __init__(self, agent: Agent, other_agents: list[Agent], **kwargs) -> None:
        super().__init__(**kwargs)
        self.agent = agent
        self.other_agents = other_agents
        self.selected_idx = 0
        self.show_targets = False

    def render(self) -> Text:
        text = Text()
        if not self.show_targets:
            for i, (key, label) in enumerate(self.ACTIONS):
                prefix = "▸ " if i == self.selected_idx else "  "
                style = "bold" if i == self.selected_idx else "dim"
                if key == "stop":
                    style = "red" if i == self.selected_idx else "dim red"
                text.append(f"{prefix}{label}\n", style=style)
        else:
            text.append("Transfer context →\n", style="dim")
            for i, agent in enumerate(self.other_agents):
                prefix = "  ▸ " if i == self.selected_idx else "    "
                style = f"bold {agent.color}" if i == self.selected_idx else "dim"
                text.append(f"{prefix}{agent.name}   {agent.project}\n", style=style)
        return text

    def move_up(self) -> None:
        max_idx = len(self.other_agents) - 1 if self.show_targets else len(self.ACTIONS) - 1
        self.selected_idx = max(0, self.selected_idx - 1)

    def move_down(self) -> None:
        max_idx = len(self.other_agents) - 1 if self.show_targets else len(self.ACTIONS) - 1
        self.selected_idx = min(max_idx, self.selected_idx + 1)

    def select(self) -> "ActionSelected | None":
        if self.show_targets:
            target = self.other_agents[self.selected_idx]
            return self.ActionSelected("transfer", self.agent, target)
        action_key = self.ACTIONS[self.selected_idx][0]
        if action_key == "transfer":
            self.show_targets = True
            self.selected_idx = 0
            return None
        return self.ActionSelected(action_key, self.agent)
