from dataclasses import dataclass, field
from enum import Enum


class AgentState(Enum):
    RUNNING = "running"
    IDLE = "idle"
    BLOCKED = "blocked"
    STOPPED = "stopped"


STATE_COLORS = {
    AgentState.RUNNING: "#3fb950",
    AgentState.IDLE: "#6B7B8D",
    AgentState.BLOCKED: "#f85149",
    AgentState.STOPPED: "#484f58",
}

MAX_TASK_LENGTH = 80


@dataclass
class Agent:
    session_id: str
    name: str
    project: str
    role: str | None = None
    task: str | None = None
    state: AgentState = field(default=AgentState.IDLE)

    @property
    def display_task(self) -> str:
        if not self.task:
            return ""
        if len(self.task) <= MAX_TASK_LENGTH:
            return self.task
        return self.task[:MAX_TASK_LENGTH - 3] + "..."

    @property
    def color(self) -> str:
        return STATE_COLORS[self.state]
