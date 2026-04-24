import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from claude_swarm.iterm_bridge import ITermBridge

@pytest.fixture
def mock_connection():
    return AsyncMock()

@pytest.fixture
def mock_app():
    app = MagicMock()
    session1 = MagicMock()
    session1.session_id = "session-1"
    session1.name = "claude"
    session2 = MagicMock()
    session2.session_id = "session-2"
    session2.name = "zsh"
    tab = MagicMock()
    tab.sessions = [session1, session2]
    window = MagicMock()
    window.tabs = [tab]
    app.windows = [window]
    return app

@pytest.mark.asyncio
async def test_scan_finds_claude_sessions(mock_connection, mock_app):
    bridge = ITermBridge(mock_connection, mock_app)
    with patch.object(bridge, '_is_claude_session', return_value=True) as mock_check:
        mock_check.side_effect = [True, False]
        sessions = await bridge.scan_sessions()
        assert len(sessions) == 1
        assert sessions[0].session_id == "session-1"

@pytest.mark.asyncio
async def test_read_project_from_session(mock_connection, mock_app):
    bridge = ITermBridge(mock_connection, mock_app)
    session = AsyncMock()
    session.async_get_variable = AsyncMock(return_value="/Users/jose/Projects/webapp")
    project = await bridge.extract_project(session)
    assert project == "webapp"

@pytest.mark.asyncio
async def test_read_task_from_buffer(mock_connection, mock_app):
    bridge = ITermBridge(mock_connection, mock_app)
    buffer_text = """some output
❯ Refactor the login component to use sessions
────────────────────────────
⏺ Working on it...
"""
    task = bridge.extract_task(buffer_text)
    assert "Refactor the login component" in task

@pytest.mark.asyncio
async def test_detect_active_state(mock_connection, mock_app):
    bridge = ITermBridge(mock_connection, mock_app)
    state = bridge.detect_state(is_outputting=True, has_error=False, is_running=True, needs_permission=False)
    from claude_swarm.models import AgentState
    assert state == AgentState.ACTIVE

@pytest.mark.asyncio
async def test_detect_idle_state(mock_connection, mock_app):
    bridge = ITermBridge(mock_connection, mock_app)
    state = bridge.detect_state(is_outputting=False, has_error=False, is_running=True, needs_permission=False)
    from claude_swarm.models import AgentState
    assert state == AgentState.IDLE

@pytest.mark.asyncio
async def test_detect_blocked_state(mock_connection, mock_app):
    bridge = ITermBridge(mock_connection, mock_app)
    state = bridge.detect_state(is_outputting=False, has_error=True, is_running=True, needs_permission=False)
    from claude_swarm.models import AgentState
    assert state == AgentState.BLOCKED

@pytest.mark.asyncio
async def test_detect_stopped_state(mock_connection, mock_app):
    bridge = ITermBridge(mock_connection, mock_app)
    state = bridge.detect_state(is_outputting=False, has_error=False, is_running=False, needs_permission=False)
    from claude_swarm.models import AgentState
    assert state == AgentState.STOPPED
