# SPDX-FileCopyrightText: 2026 Shantanu
#
# SPDX-License-Identifier: MIT

"""Tests for small, hardware-independent parts of build_platform.py."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import build_platform


class TestTimedStep(unittest.TestCase):
    def test_prints_elapsed_time(self):
        output = io.StringIO()
        with (
            patch.object(build_platform.time, "perf_counter", side_effect=(10.0, 12.5)),
            redirect_stdout(output),
            build_platform.timed_step("dependency setup"),
        ):
            pass

        self.assertIn("[timing] dependency setup: 2.50s", output.getvalue())

    def test_prints_elapsed_time_and_preserves_errors(self):
        output = io.StringIO()
        with (
            patch.object(
                build_platform.time, "perf_counter", side_effect=(10.0, 11.25)
            ),
            redirect_stdout(output),
            self.assertRaisesRegex(RuntimeError, "setup failed"),
            build_platform.timed_step("platform setup"),
        ):
            raise RuntimeError("setup failed")

        self.assertIn("[timing] platform setup: 1.25s", output.getvalue())


class TestInstalledBoardTiming(unittest.TestCase):
    def test_jaywalk_fallback_setup_is_timed_before_examples(self):
        clock = {"calls": 0, "fallback_finished": False}

        def fake_perf_counter():
            clock["calls"] += 1
            if clock["calls"] == 1:
                return 10.0
            return 15.0 if clock["fallback_finished"] else 10.5

        def fake_run(command, **kwargs):
            if command[:2] == ["git", "fetch"]:
                clock["fallback_finished"] = True

        output = io.StringIO()
        board = ("vendor:ch32:jaywalk",)
        with (
            tempfile.TemporaryDirectory() as sketchbook,
            patch.object(build_platform, "ALL_PLATFORMS", {"jaywalk": board}),
            patch.object(build_platform, "install_platform") as install_platform,
            patch.object(
                build_platform.subprocess,
                "check_output",
                side_effect=(json.dumps({"boards": []}), sketchbook),
            ),
            patch.object(build_platform.subprocess, "run", side_effect=fake_run) as run,
            patch.object(
                build_platform.time, "perf_counter", side_effect=fake_perf_counter
            ),
            redirect_stdout(output),
        ):
            with build_platform.installed_board("jaywalk") as fqbn:
                self.assertTrue(fqbn.endswith(":ch32v:adafruit_jaywalk"))
                fallback_vendor = Path(sketchbook) / "hardware" / fqbn.split(":")[0]
                self.assertTrue(fallback_vendor.is_dir())
                self.assertIn(
                    "[timing] Install platform (jaywalk): 5.00s", output.getvalue()
                )

            install_platform.assert_called_once_with("vendor:ch32", board)
            self.assertTrue(clock["fallback_finished"])
            self.assertEqual(run.call_count, 4)
            self.assertFalse(fallback_vendor.exists())


if __name__ == "__main__":
    unittest.main()
