"""Offline regression tests. No API credentials, network or user configuration."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from click.testing import CliRunner

from easydev.cli import cli
from easydev.config_manager import Config, ConfigManager


class FakeProvider:
    async def generate_text_stream(self, prompt):
        yield "value = "
        yield "42"


class CommandTests(unittest.TestCase):
    def test_streamed_commands_finish_after_writing_the_file(self):
        runner = CliRunner()
        with TemporaryDirectory() as folder, patch(
            "easydev.commands.code_commands.get_ai_provider",
            return_value=FakeProvider(),
        ), patch("pathlib.Path.home", return_value=Path(folder)):
            source = Path(folder) / "example.py"
            source.write_text("value = 40 + 2", encoding="utf-8")
            for cmd, args in [("test", []), ("refactor", ["simplify"])]:
                with self.subTest(command=cmd):
                    output = Path(folder) / f"{cmd}.py"
                    result = runner.invoke(
                        cli,
                        [
                            "code",
                            cmd,
                            str(source),
                            *args,
                            "--output",
                            str(output),
                        ],
                        input="y\ny\n",
                    )
                    self.assertEqual(result.exit_code, 0, result.output)
                    self.assertEqual(
                        output.read_text(encoding="utf-8").strip(), "value = 42"
                    )
                    self.assertEqual(
                        source.read_text(encoding="utf-8"), "value = 40 + 2"
                    )

    def test_project_configuration_is_isolated(self):
        self.assertIsNot(Config().ai_models, Config().ai_models)
        self.assertIsNot(Config().cli_settings, Config().cli_settings)
        with TemporaryDirectory() as folder:
            manager = ConfigManager(config_dir=folder)
            project = Path(folder) / "project"
            self.assertFalse(manager.switch_to_project(str(project)))
            manager.init_project_config(str(project))
            self.assertTrue(manager.switch_to_project(str(project)))
            self.assertEqual(manager.config_file, project / ".easy-dev/config.json")
