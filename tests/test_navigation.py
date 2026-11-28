"""Switching screens stays cheap: tool versions are asked once per binary, not on every switch."""
import os
import shutil
import stat
import tempfile
import unittest
from unittest import mock

from nitpix import probe


class ToolVersions(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="nitpix tools ")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.calls = os.path.join(self.dir, "calls")
        self.tool = os.path.join(self.dir, "ffprobe")
        self.write("1.0")
        probe._versions.clear()
        self.addCleanup(probe._versions.clear)
        found = mock.patch.object(probe, "find_tool", side_effect=lambda name, override=None: self.tool if name == "ffprobe" else None)
        found.start()
        self.addCleanup(found.stop)

    def write(self, version, pad=""):
        with open(self.tool, "w") as f:
            f.write(f"#!/bin/sh\necho x >> '{self.calls}'\necho 'ffprobe version {version}{pad}'\n")
        os.chmod(self.tool, os.stat(self.tool).st_mode | stat.S_IEXEC)

    def runs(self):
        return len(open(self.calls).read().split()) if os.path.exists(self.calls) else 0

    def test_asked_once_per_binary_and_again_when_it_changes(self):
        for _ in range(5):                                   # every screen switch asks; one subprocess
            tv = probe.tool_versions()
        self.assertEqual((self.runs(), tv["ffprobe"]["version"], tv["ffmpeg"]["available"]), (1, "ffprobe version 1.0", False))
        self.write("2.0", pad="  ")                          # upgraded in place: a different file
        self.assertEqual(probe.tool_versions()["ffprobe"]["version"], "ffprobe version 2.0  ")
        self.assertEqual(self.runs(), 2)
        probe.tool_versions(refresh=True)                    # an install step asks explicitly
        self.assertEqual(self.runs(), 3)
        os.remove(self.tool)                                 # gone: reported missing, not a cached version
        with mock.patch.object(probe, "find_tool", return_value=None):
            self.assertFalse(probe.tool_versions()["ffprobe"]["available"])


if __name__ == "__main__":
    unittest.main()
