# SPDX-FileCopyrightText: 2026 Shantanu
#
# SPDX-License-Identifier: MIT

"""Tests for small, hardware-independent parts of build_platform.py."""

import io
import unittest
from contextlib import redirect_stdout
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


if __name__ == "__main__":
    unittest.main()
