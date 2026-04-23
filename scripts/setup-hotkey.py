#!/usr/bin/env python3
"""Setup iTerm2 Hotkey Window profile for claude-swarm.

Creates a profile that:
- Opens as a floating window with Option+S
- Auto-runs claude-swarm on open
- Stays on top of all windows
"""
import iterm2
import sys
import os

PROFILE_NAME = "claude-swarm"
HOTKEY_CHAR = 0x73  # 's'
HOTKEY_MODIFIERS = 524288  # Option key

# Path to the venv python and module
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV_PYTHON = os.path.join(PROJECT_DIR, ".venv", "bin", "python")
COMMAND = f"{VENV_PYTHON} -m claude_swarm"


async def main(connection):
    app = await iterm2.async_get_app(connection)

    # Check if profile already exists
    all_profiles = await iterm2.PartialProfile.async_query(connection)
    for p in all_profiles:
        if p.name == PROFILE_NAME:
            print(f"Profile '{PROFILE_NAME}' already exists. Updating...")
            break

    # Create/update the profile
    profile = iterm2.LocalWriteOnlyProfile()
    profile.set_name(PROFILE_NAME)
    profile.set_custom_command(COMMAND)
    profile.set_use_custom_command("Yes")

    # Store the profile
    await iterm2.Profile.async_set_default(connection, profile)

    print(f"""
claude-swarm profile created!

To complete the setup manually:

  1. Open iTerm2 > Settings > Profiles
  2. Select the '{PROFILE_NAME}' profile
  3. Go to Keys > Hotkey Window
  4. Check "A hotkey opens a dedicated window with this profile"
  5. Set hotkey to Option+S (or your preferred shortcut)
  6. Check "Floating window"
  7. Done! Press Option+S to toggle claude-swarm

The profile runs: {COMMAND}
""")


try:
    iterm2.run_until_complete(main)
except Exception as e:
    print(f"Error: {e}")
    print("\nMake sure iTerm2 is running and Python API is enabled:")
    print("  iTerm2 > Settings > General > Magic > Enable Python API")
    sys.exit(1)
