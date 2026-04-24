from dataclasses import dataclass
from claude_swarm.models import Agent, AgentState

ERROR_PATTERNS = [
    r"error:",
    r"Error:",
    r"FAILED",
    r"exception",
    r"traceback",
    r"Permission denied",
]

# Footer-only patterns — agent CANNOT continue without user decision.
# "accept edits" is NOT blocked — agent finished, edits are just queued.
# "Esc to cancel" is the most reliable — it only appears on permission dialogs.
FOOTER_BLOCKED_PATTERNS = [
    "Esc to cancel",
]

@dataclass
class SessionInfo:
    session_id: str
    session: object  # iterm2.Session

class ITermBridge:
    def __init__(self, connection, app) -> None:
        self.connection = connection
        self.app = app

    @staticmethod
    def _clean_buffer(text: str) -> str:
        """Replace null bytes with spaces and collapse multiple spaces."""
        import re
        return re.sub(r" +", " ", text.replace("\x00", " "))

    async def _is_claude_session(self, session) -> bool:
        """Detect Claude Code by its unique terminal UI patterns."""
        try:
            # Exclude ourselves
            name = session.name or ""
            if "claude_swarm" in name.lower() or "claude-swarm" in name.lower():
                return False
            try:
                cmd = await session.async_get_variable("commandLine")
                if cmd and "claude_swarm" in cmd.lower():
                    return False
            except Exception:
                pass
            # Read buffer and look for Claude Code UI fingerprints
            buffer = await self.read_buffer(session)
            return self._buffer_is_claude(buffer)
        except Exception:
            return False

    def _buffer_is_claude(self, buffer_text: str) -> bool:
        """Check if buffer contains Claude Code UI patterns."""
        clean = self._clean_buffer(buffer_text)
        # Claude Code unique patterns — no other terminal app uses these
        patterns = [
            "? for shortcuts",      # Idle prompt footer
            "⏵⏵",                  # Accept edits indicator
            "⏵⏵ accept edits",     # Accept edits full text
            "esc to interrupt",     # Active agent footer
            "shift+tab to cycle",   # Permission prompt
            "Esc to cancel",        # Permission dialog footer
            "Co-Authored-By: Claude", # Commit messages
        ]
        for p in patterns:
            if p in clean:
                return True
        return False

    async def scan_sessions(self) -> list[SessionInfo]:
        results = []
        for window in self.app.windows:
            for tab in window.tabs:
                for session in tab.sessions:
                    if await self._is_claude_session(session):
                        results.append(SessionInfo(
                            session_id=session.session_id,
                            session=session,
                        ))
        return results

    async def extract_project(self, session) -> str:
        """Extract project name from iTerm session path variable."""
        try:
            path = await session.async_get_variable("path")
            if path:
                return path.rstrip("/").split("/")[-1]
        except Exception:
            pass
        return "unknown"

    def extract_task(self, buffer_text: str) -> str:
        """Extract the last user message from Claude Code buffer."""
        buffer_text = self._clean_buffer(buffer_text)
        lines = buffer_text.strip().split("\n")
        collecting = False
        task_lines = []
        for line in lines:
            stripped = line.strip()
            # User prompt in Claude Code starts with ❯
            if stripped.startswith("❯"):
                collecting = True
                task_lines = [stripped.lstrip("❯\xa0 ").strip()]
            elif collecting:
                # Stop at agent response or separator
                if stripped.startswith("⏺") or stripped.startswith("────"):
                    collecting = False
                elif stripped:
                    task_lines.append(stripped)
        return " ".join(task_lines).strip() if task_lines else ""

    def detect_state(self, buffer_text: str, needs_permission: bool, stable_count: int = 0) -> AgentState:
        """Detect agent state from buffer content and stability.

        stable_count: how many consecutive scans the buffer has been unchanged.
        A stable buffer (not changing) + prompt visible = IDLE.
        A changing buffer = RUNNING.
        """
        clean = self._clean_buffer(buffer_text)
        last_lines = [l.strip() for l in clean.strip().split("\n") if l.strip()][-15:]
        last_text = " ".join(last_lines)

        # BLOCKED: agent cannot continue — waiting for permission decision
        if needs_permission:
            return AgentState.BLOCKED

        # RUNNING: "esc to interrupt" means actively processing
        if "esc to interrupt" in last_text:
            return AgentState.RUNNING

        # IDLE: immediate signals
        if "? for shortcuts" in last_text:
            return AgentState.IDLE
        if "accept edits" in last_text:
            return AgentState.IDLE

        # IDLE: buffer quiet for 3+ scans and prompt visible
        if stable_count >= 3:
            has_prompt = any(
                line in ("❯", "❯\xa0", "❯ ") or line.startswith("❯\xa0")
                for line in last_lines
            )
            if has_prompt:
                return AgentState.IDLE

        # Fallback: check if last meaningful line is just the ❯ prompt
        for line in reversed(last_lines):
            if line in ("❯", "❯\xa0", "❯ "):
                return AgentState.IDLE
            if line.startswith("────"):
                continue
            break

        return AgentState.RUNNING

    def check_needs_permission(self, buffer_text: str) -> bool:
        """Check if agent needs user decision. Only checks the footer (last 3 lines).

        Returns False if 'esc to interrupt' is present — that means the agent
        is still running even if 'accept edits' appears in the footer.
        """
        clean = self._clean_buffer(buffer_text)
        footer_lines = clean.strip().split("\n")[-3:]
        footer = " ".join(footer_lines)

        # If agent is actively running, it's not blocked
        if "esc to interrupt" in footer:
            return False

        for pattern in FOOTER_BLOCKED_PATTERNS:
            if pattern in footer:
                return True
        return False

    async def set_badge(self, session, text: str, hex_color: str = "") -> None:
        try:
            from iterm2 import LocalWriteOnlyProfile, Color
            # Set text first
            profile = LocalWriteOnlyProfile()
            profile.set_badge_text(text)
            await session.async_set_profile_properties(profile)
            # Set color separately — mixing with size params causes REQUEST_MALFORMED
            if hex_color:
                color_profile = LocalWriteOnlyProfile()
                r = int(hex_color[1:3], 16)
                g = int(hex_color[3:5], 16)
                b = int(hex_color[5:7], 16)
                color_profile.set_badge_color(Color(r, g, b, 255))
                await session.async_set_profile_properties(color_profile)
        except Exception:
            pass

    async def clear_badge(self, session) -> None:
        try:
            from iterm2 import LocalWriteOnlyProfile
            profile = LocalWriteOnlyProfile()
            profile.set_badge_text("")
            await session.async_set_profile_properties(profile)
        except Exception:
            pass

    async def set_tab_title(self, session, title: str) -> None:
        try:
            from iterm2 import LocalWriteOnlyProfile
            profile = LocalWriteOnlyProfile()
            profile.set_use_custom_window_title(False)
            profile.set_custom_window_title("")
            await session.async_set_profile_properties(profile)
            await session.async_set_name(title)
        except Exception:
            pass

    async def reset_tab_title(self, session) -> None:
        """Reset tab title to iTerm's automatic naming."""
        try:
            await session.async_set_name("")
        except Exception:
            pass

    async def set_tab_color(self, session, r: int, g: int, b: int) -> None:
        try:
            from iterm2 import LocalWriteOnlyProfile, Color
            profile = LocalWriteOnlyProfile()
            profile.set_use_tab_color(True)
            profile.set_tab_color(Color(r, g, b))
            await session.async_set_profile_properties(profile)
        except Exception:
            pass

    async def clear_tab_color(self, session) -> None:
        try:
            from iterm2 import LocalWriteOnlyProfile
            profile = LocalWriteOnlyProfile()
            profile.set_use_tab_color(False)
            await session.async_set_profile_properties(profile)
        except Exception:
            pass

    async def send_text(self, session, text: str) -> None:
        await session.async_send_text(text)

    async def read_buffer(self, session, lines: int = 100) -> str:
        try:
            contents = await session.async_get_screen_contents()
            result = []
            for i in range(contents.number_of_lines):
                result.append(contents.line(i).string)
            return "\n".join(result)
        except Exception:
            return ""
