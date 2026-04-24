import os
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.timer import Timer
from textual.widgets import Input
from claude_swarm.models import Agent, AgentState
from claude_swarm.animator import Animator
from claude_swarm.names import NamePool, AGENT_COLORS
from claude_swarm.iterm_bridge import ITermBridge
from claude_swarm.context_engine import ContextEngine
from claude_swarm.widgets.agent_list import AgentList
from claude_swarm.widgets.context_menu import ContextMenu
from claude_swarm.widgets.transfer_dialog import TransferDialog

ANIMATION_FPS = 4
SCAN_INTERVAL = 2
GLITCH_DURATION = 1.0

STATE_RGB = {
    AgentState.ACTIVE: (74, 222, 128),
    AgentState.IDLE: (251, 191, 36),
    AgentState.BLOCKED: (248, 113, 113),
    AgentState.STOPPED: (107, 114, 128),
}

class ClaudeSwarmApp(App):
    CSS = """
    Screen {
        background: #0d1117;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("up", "move_up", "Up"),
        Binding("down", "move_down", "Down"),
        Binding("enter", "open_menu", "Menu"),
        Binding("escape", "close_overlay", "Back"),
        Binding("f", "focus_agent", "Focus"),
        Binding("c", "transfer_context", "Context"),
        Binding("s", "view_summary", "Summary"),
        Binding("r", "refresh", "Refresh"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._anim = Animator()
        self.name_pool = NamePool()
        self.agents: dict[str, Agent] = {}
        self.bridge: ITermBridge | None = None
        self.context_engine: ContextEngine | None = None
        self._overlay: ContextMenu | TransferDialog | None = None
        self._animation_timer: Timer | None = None
        self._scan_timer: Timer | None = None
        self._glitch_timers: dict[str, Timer] = {}
        self._prev_buffers: dict[str, str] = {}
        self._editing_role_agent: Agent | None = None
        self._rejected_sessions: set[str] = set()  # Sessions we checked and were NOT claude

        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if api_key:
            self.context_engine = ContextEngine(api_key)

    def compose(self) -> ComposeResult:
        yield AgentList(self._anim)

    async def on_mount(self) -> None:
        self._animation_timer = self.set_interval(1 / ANIMATION_FPS, self._tick_animation)
        self._scan_timer = self.set_interval(SCAN_INTERVAL, self._request_scan)
        await self._initial_scan()
        self.notify(
            "Tip: Set this as a Hotkey Window in iTerm for always-on-top",
            timeout=4,
        )

    async def _initial_scan(self) -> None:
        try:
            import iterm2
            connection = await iterm2.Connection.async_create()
            iterm_app = await iterm2.async_get_app(connection)
            self.bridge = ITermBridge(connection, iterm_app)
            # Clean badges, tab colors, and custom titles from all sessions
            for window in iterm_app.windows:
                for tab in window.tabs:
                    for session in tab.sessions:
                        await self.bridge.set_badge(session, "")
                        await self.bridge.clear_tab_color(session)
                        await self.bridge.reset_tab_title(session)
            await self._do_scan()
        except Exception as e:
            self.notify(f"iTerm2 API: {e}", severity="warning", timeout=5)

    async def _request_scan(self) -> None:
        await self._do_scan()

    async def _do_scan(self) -> None:
        if not self.bridge:
            return
        try:
            import iterm2
            self.bridge.app = await iterm2.async_get_app(self.bridge.connection)
        except Exception:
            return

        # Build map of ALL live sessions in iTerm
        all_sessions: dict[str, object] = {}
        for window in self.bridge.app.windows:
            for tab in window.tabs:
                for session in tab.sessions:
                    all_sessions[session.session_id] = session

        # 1. Discover new Claude sessions — re-check every scan because
        # iTerm session names change dynamically with subprocesses
        for sid, session in all_sessions.items():
            if sid in self.agents:
                continue  # Already tracked, don't re-verify
            if not await self.bridge._is_claude_session(session):
                continue
                name = self.name_pool.take()
                if not name:
                    continue
                project = await self.bridge.extract_project(session)
                self.agents[sid] = Agent(
                    session_id=sid,
                    name=name,
                    project=project,
                )
                # Set badge with agent name and color
                color = AGENT_COLORS.get(name, "#707b7c")
                await self.bridge.set_badge(session, name, color)

        # 2. Update all tracked agents
        for sid, agent in list(self.agents.items()):
            session = all_sessions.get(sid)
            if not session:
                # Session gone — remove agent
                self.name_pool.release(agent.name)
                self._prev_buffers.pop(sid, None)
                chars = self.query_one(AgentList)._characters
                chars.pop(sid, None)
                del self.agents[sid]
                continue

            buffer = await self.bridge.read_buffer(session)
            old_state = agent.state
            agent.task = self.bridge.extract_task(buffer) or agent.task
            needs_permission = self.bridge.check_needs_permission(buffer)
            agent.state = self.bridge.detect_state(buffer, needs_permission)
            if agent.state != old_state:
                self._trigger_glitch(sid)
                if agent.state == AgentState.BLOCKED:
                    self.bell()
                    self.notify(
                        f"{agent.name} needs attention!",
                        severity="warning", timeout=5,
                    )

        self.query_one(AgentList).set_agents(list(self.agents.values()))

    def _tick_animation(self) -> None:
        self.query_one(AgentList).refresh()

    def _trigger_glitch(self, agent_id: str) -> None:
        char_widgets = self.query_one(AgentList)._characters
        if agent_id in char_widgets:
            char_widgets[agent_id].glitching = True
            if agent_id in self._glitch_timers:
                self._glitch_timers[agent_id].stop()
            self._glitch_timers[agent_id] = self.set_timer(
                GLITCH_DURATION,
                lambda aid=agent_id: self._end_glitch(aid),
            )

    def _end_glitch(self, agent_id: str) -> None:
        char_widgets = self.query_one(AgentList)._characters
        if agent_id in char_widgets:
            char_widgets[agent_id].glitching = False

    def action_move_up(self) -> None:
        if self._overlay:
            self._overlay.move_up()
            self._overlay.refresh()
        else:
            self.query_one(AgentList).move_up()

    def action_move_down(self) -> None:
        if self._overlay:
            self._overlay.move_down()
            self._overlay.refresh()
        else:
            self.query_one(AgentList).move_down()

    def action_open_menu(self) -> None:
        if isinstance(self._overlay, ContextMenu):
            result = self._overlay.select()
            if result:
                self._overlay.remove()
                self._overlay = None
                self.post_message(result)
            else:
                self._overlay.refresh()
            return
        if isinstance(self._overlay, TransferDialog):
            result = self._overlay.select()
            self._overlay.remove()
            self._overlay = None
            self.post_message(result)
            return
        agent = self.query_one(AgentList).get_selected()
        if agent:
            others = [a for a in self.agents.values() if a.session_id != agent.session_id]
            menu = ContextMenu(agent, others)
            self.mount(menu)
            self._overlay = menu

    def action_close_overlay(self) -> None:
        if self._overlay:
            self._overlay.remove()
            self._overlay = None

    async def on_context_menu_action_selected(self, event: ContextMenu.ActionSelected) -> None:
        if event.action == "transfer" and event.target:
            dialog = TransferDialog(event.agent, event.target)
            self.mount(dialog)
            self._overlay = dialog
        elif event.action == "focus" and self.bridge:
            pass
        elif event.action == "role":
            self._editing_role_agent = event.agent
            role_input = Input(
                placeholder="Role (e.g. frontend, tests, devops)",
                value=event.agent.role or "",
                id="role-input",
            )
            role_input.styles.width = 38
            role_input.styles.layer = "overlay"  # type: ignore
            self.mount(role_input)
            self._overlay = role_input
            role_input.focus()
        elif event.action == "summary":
            pass

    async def on_transfer_dialog_mode_selected(self, event: TransferDialog.ModeSelected) -> None:
        if not self.bridge:
            return
        source_session = None
        target_session = None
        for info in await self.bridge.scan_sessions():
            if info.session_id == event.source.session_id:
                source_session = info.session
            if info.session_id == event.target.session_id:
                target_session = info.session

        if event.mode == "request":
            if not source_session:
                return
            prompt = (
                "Give me a summary of what you've done so far. "
                "Wrap it between ---summary--- at the start and ---summary--- at the end.\n"
            )
            await self.bridge.send_text(source_session, prompt)
            self.notify(f"Requested summary from {event.source.name}", timeout=3)

        elif event.mode == "send":
            if not source_session or not target_session:
                return
            buffer = await self.bridge.read_buffer(source_session)
            # Extract content between ---summary--- markers
            marker = "---summary---"
            parts = buffer.split(marker)
            if len(parts) >= 3:
                summary = parts[-2].strip()
                payload = (
                    f"--- context from {event.source.name} ---\n"
                    f"{summary}\n"
                    f"--- end context ---\n"
                )
                await self.bridge.send_text(target_session, payload)
                self.notify(f"Sent to {event.target.name}", timeout=3)
            else:
                self.notify(
                    f"No ---summary--- found in {event.source.name}",
                    severity="warning", timeout=4,
                )

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if self._editing_role_agent:
            role = event.value.strip()
            self._editing_role_agent.role = role if role else None
            # Update badge with name + role
            agent = self._editing_role_agent
            badge = f"{agent.name}\n{role}" if role else agent.name
            color = AGENT_COLORS.get(agent.name, "#707b7c")
            self.run_worker(self._update_badge(agent.session_id, badge, color))
            self._editing_role_agent = None
        event.input.remove()
        self._overlay = None

    async def _update_badge(self, session_id: str, text: str, color: str) -> None:
        if not self.bridge:
            return
        all_sessions = {}
        for window in self.bridge.app.windows:
            for tab in window.tabs:
                for session in tab.sessions:
                    all_sessions[session.session_id] = session
        session = all_sessions.get(session_id)
        if session:
            await self.bridge.set_badge(session, text, color)

    def action_focus_agent(self) -> None:
        agent = self.query_one(AgentList).get_selected()
        if agent and self.bridge:
            self.run_worker(self._focus_in_iterm(agent.session_id))

    async def _focus_in_iterm(self, session_id: str) -> None:
        if not self.bridge:
            return
        for info in await self.bridge.scan_sessions():
            if info.session_id == session_id:
                await info.session.async_activate()
                break

    def action_transfer_context(self) -> None:
        self.action_open_menu()

    def action_view_summary(self) -> None:
        pass

    async def action_refresh(self) -> None:
        await self._do_scan()
