from textual.widget import Widget
from textual.containers import Horizontal
from rich.text import Text
from claude_swarm.models import Agent, AgentState, STATE_COLORS
from claude_swarm.animator import Animator
from claude_swarm.widgets.ascii_character import AsciiCharacter

class AgentRow(Widget):
    """Single agent row: spinner + name + project + role + task + ASCII char"""

    DEFAULT_CSS = """
    AgentRow {
        height: auto;
        padding: 0 1;
    }
    AgentRow.selected {
        background: #1a2332;
    }
    """

    def __init__(self, agent: Agent, animator: Animator, **kwargs) -> None:
        super().__init__(**kwargs)
        self.agent = agent
        self.animator = animator
        self.ascii_char = AsciiCharacter(agent.session_id, animator)

    def render(self) -> Text:
        a = self.agent
        color = a.color

        spinner = self.animator.advance(a.session_id, a.state, "spinner")

        line1 = Text()
        line1.append(f"{spinner} ", style=color)
        line1.append(f"{a.name}", style=f"bold {color}")
        line1.append(f"   {a.project}", style="dim")
        if a.role:
            line1.append(f"  {a.role}", style="#d2a8ff")

        task = a.display_task
        line2 = Text()
        if task:
            line2.append(f"  {task}", style="dim italic")

        text = Text()
        text.append_text(line1)
        text.append("\n")
        if task:
            text.append_text(line2)

        return text
