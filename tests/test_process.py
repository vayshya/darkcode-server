import os
import subprocess
import tempfile
import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch

PROCESS_PATH = Path(__file__).resolve().parents[1] / "src" / "darkcode_server" / "process.py"
PROCESS_SPEC = spec_from_file_location("darkcode_process", PROCESS_PATH)
PROCESS_MODULE = module_from_spec(PROCESS_SPEC)
PROCESS_SPEC.loader.exec_module(PROCESS_MODULE)
claude_command = PROCESS_MODULE.claude_command


class ClaudeCommandTests(unittest.TestCase):
    def test_non_windows_uses_resolved_executable_directly(self):
        with patch.object(PROCESS_MODULE.os, "name", "posix"):
            with patch.object(PROCESS_MODULE.shutil, "which", return_value="/usr/bin/claude"):
                self.assertEqual(claude_command("--version"), ["/usr/bin/claude", "--version"])

    def test_windows_cmd_shim_uses_comspec_and_preserves_arguments(self):
        with patch.object(PROCESS_MODULE.os, "name", "nt"):
            with patch.object(
                PROCESS_MODULE.shutil,
                "which",
                return_value=r"C:\Program Files\Claude\claude.cmd",
            ):
                with patch.dict(os.environ, {"COMSPEC": r"C:\Windows\System32\cmd.exe"}):
                    self.assertEqual(
                        claude_command("-p", "--resume", "123e4567-e89b-12d3-a456-426614174000"),
                        [
                            r"C:\Windows\System32\cmd.exe",
                            "/d",
                            "/c",
                            r"C:\Program Files\Claude\claude.cmd",
                            "-p",
                            "--resume",
                            "123e4567-e89b-12d3-a456-426614174000",
                        ],
                    )

    def test_windows_executable_is_not_wrapped(self):
        with patch.object(PROCESS_MODULE.os, "name", "nt"):
            with patch.object(
                PROCESS_MODULE.shutil,
                "which",
                return_value=r"C:\Program Files\Claude\claude.exe",
            ):
                self.assertEqual(
                    claude_command("--version"),
                    [r"C:\Program Files\Claude\claude.exe", "--version"],
                )

    def test_windows_batch_launcher_rejects_shell_metacharacters_in_arguments(self):
        with patch.object(PROCESS_MODULE.os, "name", "nt"):
            with patch.object(
                PROCESS_MODULE.shutil,
                "which",
                return_value=r"C:\Claude\claude.cmd",
            ):
                with self.assertRaises(ValueError):
                    claude_command("--resume", "session-id & whoami")

    def test_windows_batch_launcher_rejects_shell_metacharacters_in_path(self):
        with patch.object(PROCESS_MODULE.os, "name", "nt"):
            with patch.object(
                PROCESS_MODULE.shutil,
                "which",
                return_value=r"C:\Tools&Utilities\claude.cmd",
            ):
                with self.assertRaises(ValueError):
                    claude_command("--version")

    @unittest.skipUnless(os.name == "nt", "Windows command-shim integration test")
    def test_windows_cmd_shim_executes_from_path_with_spaces(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            shim_dir = Path(temp_dir) / "Claude CLI"
            shim_dir.mkdir()
            shim = shim_dir / "claude.cmd"
            shim.write_text("@echo off\r\necho %1\r\necho %2\r\n", encoding="utf-8")

            with patch.dict(
                os.environ,
                {"PATH": str(shim_dir), "PATHEXT": ".COM;.EXE;.BAT;.CMD"},
            ):
                result = subprocess.run(
                    claude_command("first", "second"),
                    capture_output=True,
                    text=True,
                    check=True,
                )

            self.assertEqual(result.stdout.splitlines(), ["first", "second"])


if __name__ == "__main__":
    unittest.main()
