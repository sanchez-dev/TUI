# claude-swarm — Design Spec

## Overview

A TUI (Terminal UI) application that acts as a floating control panel for managing multiple Claude Code agents running in iTerm2 panels. Built with Python + Textual, it provides real-time visibility into agent status, navigation, and context transfer between agents.

## Problem

When working with 4-6 simultaneous Claude Code agents in iTerm2 splits:
1. **Lost context** — All panels look similar, hard to know what each agent is doing
2. **Tedious context transfer** — Copy-pasting information between agents is manual and slow
3. **No status overview** — No quick way to see which agents are active, idle, or blocked

## Architecture

Three components:

```
┌──────────────┐       Python API       ┌──────────────┐
│  claude-     │◄─────────────────────► │   iTerm2     │
│  swarm TUI   │  - list sessions       │              │
│              │  - read buffers        │  Panel 1 ☖   │
│  Crash  ☖   │  - set badges/colors   │  Panel 2 ☖   │
│  Acid   ☖   │  - send text           │  Panel 3 ☖   │
│  Cereal ☖   │  - monitor processes   │  Panel 4 ☖   │
└──────────────┘                        └──────────────┘
       │
       ▼
┌──────────────┐
│   Context    │
│   Engine     │
│              │
│  - auto-sum  │
│  - manual    │
│  - both      │
└──────────────┘
```

### 1. TUI App (Textual)

The visual interface. Runs in its own iTerm window configured as floating/always-on-top.

### 2. iTerm Bridge (Python API)

Connects to iTerm2 via its Python scripting API. Handles detection, monitoring, and interaction with agent panels.

### 3. Context Engine

Generates summaries and manages context transfer between agents.

## TUI Interface

### Layout

Minimalist design. No box borders — only line separators. All elements colored by agent state.

```
claude-swarm                          4 agents

⠋ Crash Override   webapp
  Refactoring login component
  and updating auth validation...
──────────────────────────────────────────
⠋ Acid Burn        webapp
  API endpoints for auth
──────────────────────────────────────────
◇ Cereal Killer   webapp  tests
  Waiting for changes...
──────────────────────────────────────────
✖ Lord Nikon       infra
  CI pipeline fix — blocked on
  missing credentials for stag...
──────────────────────────────────────────
q·quit  f·focus  c·ctx  r·refresh
```

### Agent Entry Anatomy

```
⠋ Crash Override   webapp  frontend
↑       ↑            ↑        ↑
status  name         project  role (optional)
spinner (Hackers)    (auto)   (manual)

  Refactoring login component and
  updating auth validation logic...
  ↑
  task (auto, max 2 lines, ellipsis)
```

- **Name:** Random from Hackers (1995) pool. Assigned on agent detection.
- **Project:** Auto-detected from working directory in terminal prompt.
- **Role:** Optional, manually assigned by user. If not set, not displayed.
- **Task:** Auto-detected from last user prompt to agent. Max 2 lines, truncated with `...`.

### Agent Names Pool (max 8)

From the 1995 film "Hackers":

1. Crash Override
2. Acid Burn
3. Cereal Killer
4. Lord Nikon
5. Phantom Phreak
6. The Plague
7. Razor
8. Blade

Names are assigned randomly when a new agent is detected. Each name is used only once per session.

### ASCII Characters

Each agent has an animated ASCII character reflecting its state:

```
Active        Idle         Blocked       Stopped

 (•_•)        (z_z)        (!_!)         (x_x)
   ☖            ☖             ☖            ☖
```

#### Face Animations

| State | Frames | Color |
|-------|--------|-------|
| Active | `(•_•)` `(°_°)` | Green |
| Idle | `(z_z)` `(Z_Z)` | Orange |
| Blocked | `(!_!)` `(!!_!!)` `(!!!_!!!)` `(!!_!!)` `(!_!)` | Red |
| Stopped | `(x_x)` | Grey, no animation |

#### Body Animations

| State | Frames | Color |
|-------|--------|-------|
| Active | `\|` `/` `—` `\` (rotation) | Green |
| Idle | `Z` `z` (alternating) | Orange |
| Blocked | `!` `!!` `!!!` `!!` `!` (pulse) | Red |
| Stopped | `.` (static) | Grey |

The `☖` body icon is always static below the face. The body animation character (rotation, Z/z, !/!!/!!!, dot) replaces the status spinner indicator at the left of the agent name — not rendered near the `☖`.

#### State Transition Glitch

When an agent changes state, a ~200ms "glitch" animation plays:
- Eye characters randomize rapidly
- Color cycles through random colors from the palette
- After 200ms, settles into the new state's face/color

This creates a visual "signal interference" effect during reconfiguration.

### Status Indicators (Spinner)

| State | Indicator | Description |
|-------|-----------|-------------|
| Active | `⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏` | Braille spinner rotating |
| Idle | `◇` | Empty diamond |
| Blocked | `✖` | Cross mark |
| Stopped | `○` | Empty circle |

### Navigation (Keyboard Only)

No mouse interaction — avoids conflicts with iTerm's own right-click menu.

| Key | Action |
|-----|--------|
| `↑` `↓` | Navigate between agents |
| `Enter` | Open context menu for selected agent |
| `c` | Quick: transfer context |
| `f` | Quick: focus agent's panel in iTerm |
| `s` | Quick: view agent summary |
| `r` | Refresh agent list |
| `q` | Quit claude-swarm |
| `Esc` | Close menu / go back |

### Context Menu

Opened with `Enter` on the selected agent:

```
Transfer context →
  Acid Burn       webapp
  Cereal Killer   webapp
  Lord Nikon      infra
─────────────────────────
Focus in iTerm
Edit role
View summary
Stop agent
```

## iTerm Bridge

### Agent Detection

- Connects to iTerm2 via `iterm2` Python library
- Scans all sessions/panes for running `claude` processes
- Monitors continuously — new Claude agents are auto-detected
- Assigns a random Hackers name on detection

### Buffer Reading

- Reads terminal content via `session.get_contents()`
- Extracts working directory (project) from shell prompt
- Extracts last user instruction (task) — truncated to 2 lines with `...`
- Detects state:
  - **Active:** Agent is generating output
  - **Idle:** Agent is waiting for user input
  - **Blocked:** Agent output contains error patterns
  - **Stopped:** Claude process is no longer running

### Visual Sync with iTerm

- Sets **badge** on each agent's iTerm panel with its Hackers name
- Syncs **tab/panel color** in iTerm with the agent's state color
- This way iTerm panels themselves become identifiable without the widget

### Context Injection

- Writes text to target panel via `session.send_text()`
- Context arrives as if the user typed/pasted it

## Context Engine

### Transfer Modes

**Auto-summary:**
- Reads last N lines from source agent's buffer
- Sends to Claude API for condensed briefing
- Briefing includes: actions taken, decisions made, files modified, errors found
- Injected with clear delimiters:

```
--- context from Crash Override ---
Summary: Refactored login component. Changed auth
validation from JWT to session-based. Modified
files: src/auth/login.tsx, src/api/session.ts.
Found bug: session expiry not handled.
--- end context ---
```

**Manual selection:**
- Plugin focuses the source agent's panel in iTerm
- User selects desired text
- Returns to widget, chooses destination
- Selected text is injected into target agent

**Both:**
- Generates auto-summary first
- Lets user add manual text
- Sends combined context to destination

### API Dependency

Auto-summary requires a Claude API key. The plugin uses the Claude API directly for summarization — natural since the tool is already part of the Claude ecosystem.

## Tech Stack

- **Language:** Python
- **TUI Framework:** Textual (by the Rich team)
- **iTerm Integration:** `iterm2` Python API
- **Summarization:** Claude API (Anthropic SDK)
- **Platform:** macOS only (iTerm2 dependency)

## Constraints

- Maximum 8 simultaneous agents
- macOS only (iTerm2 is macOS-exclusive)
- Requires iTerm2 with Python API enabled
- Requires Claude API key for auto-summary feature
- Keyboard-only navigation (no mouse) to avoid iTerm conflicts
