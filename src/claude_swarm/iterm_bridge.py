import re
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

PERMISSION_PATTERNS = [
    r"Allow\?",
    r"allow\?",
    r"\(y/n\)",
    r"\(Y/n\)",
    r"Do you want to proceed",
    r"Press Enter to confirm",
    r"approve",
    r"Allow once",
    r"Allow always",
    r"Deny",
    r"accept edits",
    r"shift\+tab to cycle",
    r"Would you like me to",
]

@dataclass
class SessionInfo:
    session_id: str
    session: object  # iterm2.Session

class ITermBridge:
    def __init__(self, connection, app) -> None:
        self.connection = connection
        self.app = app

    async def _is_claude_session(self, session) -> bool:
        try:
            name = session.name or ""
            # Exclude ourselves
            if "claude-swarm" in name.lower() or "claude_swarm" in name.lower():
                return False
            # Already tagged by us — always a claude session
            if "--[" in name and "]--" in name:
                return True
            # Check commandLine variable
            try:
                cmd = await session.async_get_variable("commandLine")
                if cmd and "claude_swarm" in cmd.lower():
                    return False
                if cmd and "claude" in cmd.lower():
                    return True
            except Exception:
                pass
            # Fallback: check session name
            return "claude" in name.lower()
        except Exception:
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
        buffer_text = buffer_text.replace("\x00", "")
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

    def detect_state(
        self, is_outputting: bool, has_error: bool, is_running: bool, needs_permission: bool
    ) -> AgentState:
        if not is_running:
            return AgentState.STOPPED
        if needs_permission or has_error:
            return AgentState.BLOCKED
        if is_outputting:
            return AgentState.ACTIVE
        return AgentState.IDLE

    def check_errors(self, buffer_text: str) -> bool:
        clean = buffer_text.replace("\x00", "")
        for pattern in ERROR_PATTERNS:
            if re.search(pattern, clean):
                return True
        return False

    def check_needs_permission(self, buffer_text: str) -> bool:
        """Check if agent is waiting for user permission."""
        # Clean null bytes that iTerm injects between characters
        clean = buffer_text.replace("\x00", "")
        last_lines = "\n".join(clean.strip().split("\n")[-20:])
        for pattern in PERMISSION_PATTERNS:
            if re.search(pattern, last_lines, re.IGNORECASE):
                return True
        return False

    async def set_badge(self, session, text: str) -> None:
        try:
            from iterm2 import LocalWriteOnlyProfile
            profile = LocalWriteOnlyProfile()
            profile.set_badge_text(text)
            profile.set_badge_max_width(0.15)
            profile.set_badge_max_height(0.1)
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
