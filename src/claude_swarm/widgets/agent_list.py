from textual.widget import Widget
from textual.message import Message
from rich.text import Text
from claude_swarm.models import Agent
from claude_swarm.animator import Animator
from claude_swarm.names import AGENT_COLORS
from claude_swarm.widgets.ascii_character import AsciiCharacter

class AgentList(Widget):
    """Scrollable list of agents with keyboard navigation."""

    DEFAULT_CSS = """
    AgentList {
        width: 100%;
        max-width: 38;
        height: 100%;
    }
    """

    class AgentSelected(Message):
        def __init__(self, agent: Agent) -> None:
            super().__init__()
            self.agent = agent

    def __init__(self, animator: Animator, **kwargs) -> None:
        super().__init__(**kwargs)
        self.agents: list[Agent] = []
        self.animator = animator
        self.selected_idx = 0
        self._characters: dict[str, AsciiCharacter] = {}

    def set_agents(self, agents: list[Agent]) -> None:
        self.agents = agents
        self.selected_idx = min(self.selected_idx, max(0, len(agents) - 1))
        for agent in agents:
            if agent.session_id not in self._characters:
                self._characters[agent.session_id] = AsciiCharacter(
                    agent.session_id, self.animator
                )
            self._characters[agent.session_id].state = agent.state

    def render(self) -> Text:
        text = Text()
        text.append("claude-swarm", style="dim")
        count = len(self.agents)
        text.append(f"  {count} agents\n\n", style="dim")

        for i, agent in enumerate(self.agents):
            is_selected = i == self.selected_idx
            state_color = agent.color
            name_color = AGENT_COLORS.get(agent.name, state_color)

            spinner = self.animator.advance(agent.session_id, agent.state, "spinner")

            char = self._characters.get(agent.session_id)
            if char:
                char.advance_frame()
                face = char.face_text
            else:
                face = "(•_•)"

            sel = "▸" if is_selected else " "

            # Line 1: face (state color)
            l1 = Text()
            l1.append(f"{sel} {spinner} {face}", style=state_color)
            text.append_text(l1)
            text.append("\n")

            # Line 2: name (unique agent color)
            l2 = Text()
            l2.append(f"  {agent.name}", style=f"bold {name_color}")
            text.append_text(l2)
            text.append("\n")

            # Line 3: project + role + task
            l3 = Text()
            l3.append(f"  {agent.project}", style="dim")
            if agent.role:
                l3.append(f" {agent.role}", style="#d2a8ff")
            task = agent.display_task
            if task:
                l3.append(f" {task}", style="dim italic")
            text.append_text(l3)
            text.append("\n")

            text.append("──────────────────────────\n", style="dim")

        text.append("q·quit f·focus c·ctx r·ref", style="dim")
        return text

    def move_up(self) -> None:
        self.selected_idx = max(0, self.selected_idx - 1)

    def move_down(self) -> None:
        self.selected_idx = min(len(self.agents) - 1, self.selected_idx + 1)

    def get_selected(self) -> Agent | None:
        if 0 <= self.selected_idx < len(self.agents):
            return self.agents[self.selected_idx]
        return None
