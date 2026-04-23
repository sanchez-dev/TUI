from textual.widget import Widget
from textual.reactive import reactive
from rich.text import Text
from claude_swarm.models import AgentState, STATE_COLORS
from claude_swarm.animator import Animator

BODY = "☖"

class AsciiCharacter(Widget):
    """Animated ASCII character showing agent state: (•_•) ☖"""

    DEFAULT_CSS = """
    AsciiCharacter {
        width: 10;
        height: 2;
    }
    """

    state: reactive[AgentState] = reactive(AgentState.IDLE)
    face_text: reactive[str] = reactive("(z_z)")
    glitching: reactive[bool] = reactive(False)

    def __init__(self, agent_id: str, animator: Animator, **kwargs) -> None:
        super().__init__(**kwargs)
        self.agent_id = agent_id
        self.animator = animator

    def render(self) -> Text:
        color = STATE_COLORS[self.state] if not self.glitching else "white"
        text = Text()
        text.append(f" {self.face_text}\n", style=color)
        text.append(f"   {BODY}", style=color)
        return text

    def advance_frame(self) -> None:
        if self.glitching:
            color, face = self.animator.glitch_frame()
            self.face_text = face
        else:
            self.face_text = self.animator.advance(self.agent_id, self.state, "face")
