from claude_swarm.animator import Animator
from claude_swarm.models import AgentState


def test_running_face_frames():
    a = Animator()
    frames = a.face_frames(AgentState.RUNNING)
    assert frames == ["(•_•)", "(°_°)"]


def test_idle_face_frames():
    a = Animator()
    frames = a.face_frames(AgentState.IDLE)
    assert frames == ["(z_z)", "(Z_Z)"]


def test_blocked_face_frames():
    a = Animator()
    frames = a.face_frames(AgentState.BLOCKED)
    assert frames == ["(!_!)", "(!!_!!)", "(!!!_!!!)", "(!!_!!)", "(!_!)"]


def test_stopped_face_frames():
    a = Animator()
    frames = a.face_frames(AgentState.STOPPED)
    assert frames == ["(x_x)"]


def test_spinner_frames():
    a = Animator()
    assert a.spinner_frames(AgentState.RUNNING) == list("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏")
    assert a.spinner_frames(AgentState.IDLE) == ["◇"]
    assert a.spinner_frames(AgentState.BLOCKED) == ["✖"]
    assert a.spinner_frames(AgentState.STOPPED) == ["○"]


def test_body_animation_frames():
    a = Animator()
    assert a.body_frames(AgentState.RUNNING) == ["|", "/", "—", "\\"]
    assert a.body_frames(AgentState.IDLE) == ["Z", "z"]
    assert a.body_frames(AgentState.BLOCKED) == ["!", "!!", "!!!", "!!", "!"]
    assert a.body_frames(AgentState.STOPPED) == ["."]


def test_advance_frame():
    a = Animator()
    f0 = a.advance("agent-1", AgentState.RUNNING, "face")
    f1 = a.advance("agent-1", AgentState.RUNNING, "face")
    assert f0 == "(•_•)"
    assert f1 == "(°_°)"


def test_glitch_produces_random_colors():
    a = Animator()
    colors = set()
    for _ in range(20):
        color, _ = a.glitch_frame()
        colors.add(color)
    assert len(colors) > 1  # multiple random colors
