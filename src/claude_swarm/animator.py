import random
from claude_swarm.models import AgentState

FACE_FRAMES = {
    AgentState.RUNNING: ["(•_•)", "(°_°)"],
    AgentState.IDLE: ["(z_z)", "(Z_Z)"],
    AgentState.BLOCKED: ["(!_!)", "(!!_!!)", "(!!!_!!!)", "(!!_!!)", "(!_!)"],
    AgentState.STOPPED: ["(x_x)"],
}

SPINNER_FRAMES = {
    AgentState.RUNNING: list("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"),
    AgentState.IDLE: ["◇"],
    AgentState.BLOCKED: ["✖"],
    AgentState.STOPPED: ["○"],
}

BODY_FRAMES = {
    AgentState.RUNNING: ["|", "/", "—", "\\"],
    AgentState.IDLE: ["Z", "z"],
    AgentState.BLOCKED: ["!", "!!", "!!!", "!!", "!"],
    AgentState.STOPPED: ["."],
}

GLITCH_EYES = list("•°×!?#@*%&=~")
GLITCH_COLORS = ["#3fb950", "#f85149", "#f0883e", "#58a6ff", "#d2a8ff", "#39d2c0", "#fbbf24", "#f472b6"]


class Animator:
    def __init__(self) -> None:
        self._counters: dict[str, int] = {}

    def face_frames(self, state: AgentState) -> list[str]:
        return FACE_FRAMES[state]

    def spinner_frames(self, state: AgentState) -> list[str]:
        return SPINNER_FRAMES[state]

    def body_frames(self, state: AgentState) -> list[str]:
        return BODY_FRAMES[state]

    def advance(self, agent_id: str, state: AgentState, kind: str) -> str:
        frames_map = {"face": FACE_FRAMES, "spinner": SPINNER_FRAMES, "body": BODY_FRAMES}
        frames = frames_map[kind][state]
        key = f"{agent_id}:{kind}"
        idx = self._counters.get(key, 0)
        frame = frames[idx % len(frames)]
        self._counters[key] = idx + 1
        return frame

    def glitch_frame(self) -> tuple[str, str]:
        eye = random.choice(GLITCH_EYES)
        color = random.choice(GLITCH_COLORS)
        face = f"({eye}_{eye})"
        return color, face

    def reset(self, agent_id: str) -> None:
        keys = [k for k in self._counters if k.startswith(f"{agent_id}:")]
        for k in keys:
            del self._counters[k]
