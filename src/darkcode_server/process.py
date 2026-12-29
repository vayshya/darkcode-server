"""Helpers for launching external command-line tools."""

import os
import re
import shutil

_WINDOWS_SAFE_ARGUMENT = re.compile(r"^[A-Za-z0-9_./:\\-]+$")
_WINDOWS_SHELL_METACHARACTERS = frozenset("&|<>^()%!")


def claude_command(*args: str) -> list[str]:
    """Build a command that launches Claude Code on the current platform.

    Windows cannot execute .cmd and .bat files directly through CreateProcess.
    Route those launchers through cmd.exe while keeping the command as an
    argument list. Only simple CLI tokens are accepted for batch launchers
    because cmd.exe interprets shell metacharacters.
    """
    executable = shutil.which("claude") or "claude"

    if os.name == "nt" and executable.lower().endswith((".cmd", ".bat")):
        if any(character in executable for character in _WINDOWS_SHELL_METACHARACTERS):
            raise ValueError("Unsafe path for Windows command-shim launch")
        if any(not _WINDOWS_SAFE_ARGUMENT.fullmatch(arg) for arg in args):
            raise ValueError("Unsafe argument for Windows command-shim launch")

        return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", executable, *args]

    return [executable, *args]
