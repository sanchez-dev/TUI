from claude_swarm.models import Agent, AgentState

def test_agent_creation():
    agent = Agent(
        session_id="session-1",
        name="Crash Override",
        project="webapp",
    )
    assert agent.name == "Crash Override"
    assert agent.state == AgentState.IDLE
    assert agent.role is None
    assert agent.task is None

def test_agent_state_enum():
    assert AgentState.ACTIVE.value == "active"
    assert AgentState.IDLE.value == "idle"
    assert AgentState.BLOCKED.value == "blocked"
    assert AgentState.STOPPED.value == "stopped"

def test_agent_task_truncation():
    long_task = "A" * 200
    agent = Agent(session_id="s1", name="Acid Burn", project="x")
    agent.task = long_task
    assert len(agent.display_task) <= 80
    assert agent.display_task.endswith("...")

def test_agent_color():
    agent = Agent(session_id="s1", name="Crash Override", project="x")
    agent.state = AgentState.ACTIVE
    assert agent.color == "green"
    agent.state = AgentState.IDLE
    assert agent.color == "orange"
    agent.state = AgentState.BLOCKED
    assert agent.color == "red"
    agent.state = AgentState.STOPPED
    assert agent.color == "grey"
