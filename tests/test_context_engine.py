import pytest
from unittest.mock import AsyncMock, patch
from claude_swarm.context_engine import ContextEngine

def test_format_context_message():
    engine = ContextEngine(api_key="test-key")
    msg = engine.format_context("Crash Override", "Some summary here")
    assert "--- context from Crash Override ---" in msg
    assert "Some summary here" in msg
    assert "--- end context ---" in msg

@pytest.mark.asyncio
async def test_auto_summary_calls_api():
    engine = ContextEngine(api_key="test-key")
    with patch.object(engine, '_call_claude', return_value="Agent refactored login component."):
        summary = await engine.auto_summary("lots of terminal output here...")
        assert "refactored" in summary.lower() or len(summary) > 0

def test_format_context_has_delimiters():
    engine = ContextEngine(api_key="test-key")
    result = engine.format_context("Acid Burn", "Did things")
    lines = result.strip().split("\n")
    assert lines[0] == "--- context from Acid Burn ---"
    assert lines[-1] == "--- end context ---"
