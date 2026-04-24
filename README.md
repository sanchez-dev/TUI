# Crew

A floating TUI control panel for managing multiple Claude Code agents running in iTerm2.

```
 ┌──────────────────────────────────────────┐
 │  Crew                          4 agents  │
 │──────────────────────────────────────────│
 │  ⠋ (•_•) Crash Override  iterm-plugin   │
 │  ◇ (z_z) Acid Burn       webapp         │
 │  ✖ (!_!) Cereal Killer   api-server     │
 │  ◇ (z_z) Lord Nikon      docs           │
 └──────────────────────────────────────────┘
```

Crew detects Claude Code sessions in iTerm2 by reading terminal buffer patterns, tracks their state in real-time, and gives you a single place to see what all your agents are doing.

## Requirements

- macOS
- iTerm2 with Python API enabled
- Python 3.12+
- Claude Code running in iTerm2 panels

## Install

```bash
git clone https://github.com/josesanchez/crew.git
cd crew
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Run

```bash
source .venv/bin/activate
python -m claude_swarm
```

For always-on-top access, configure it as an iTerm2 Hotkey Window:

1. iTerm2 > Preferences > Profiles
2. Create a new profile called "crew"
3. Under Keys > Hotkey Window, enable and set your shortcut (e.g. `Shift+Cmd+S`)
4. Check "Floating window"
5. Set the command to run `crew` on launch

## States

| State | Indicator | Meaning |
|-------|-----------|---------|
| **RUNNING** | `⠋ (•_•)` green | Agent is working, buffer is changing |
| **IDLE** | `◇ (z_z)` blue | Agent finished, waiting for input |
| **BLOCKED** | `✖ (!_!)` red | Agent needs your decision (permissions) |
| **STOPPED** | `○ (x_x)` grey | Claude exited, disappears after 20s |

## Controls

| Key | Action |
|-----|--------|
| `Up/Down` | Navigate agents |
| `Enter` | Open context menu |
| `f` | Focus agent in iTerm |
| `c` | Transfer context between agents |
| `s` | View agent summary |
| `r` | Force refresh |
| `Esc` | Close menu |
| `q` | Quit |

## How it works

Crew scans iTerm2 sessions every second, reading terminal buffers to detect Claude Code by its unique UI patterns (`? for shortcuts`, `esc to interrupt`, `Esc to cancel`). It tracks buffer changes over time to determine state:

- **Buffer changing** between scans = RUNNING
- **Buffer quiet** for 3+ seconds with prompt visible = IDLE
- **Permission dialog** in footer (`Esc to cancel`) = BLOCKED
- **No Claude patterns** in buffer = STOPPED

Each agent gets a random name from the 1995 film Hackers and a unique color. Badges appear on iTerm panels to identify which agent is which.

## Context Transfer

Transfer context between agents in two steps:

1. Select source agent > Transfer > Request summary
2. Agent wraps its summary in `---summary---` markers
3. Select target agent > Transfer > Send summary

## Agent Names

Names are drawn from Hackers (1995):

Crash Override, Acid Burn, Cereal Killer, Lord Nikon, Phantom Phreak, The Plague, Razor, Blade

## License

MIT
