"""Offline launcher checks. No browser, user profiles or network required."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import pku_local as app


class DirectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.temp = self.root / "Temp"
        self.temp.mkdir()
        self.page = self.root / "test path" / "pku_check.html"
        self.page.parent.mkdir()
        self.page.touch()
        self.ff = self.root / "Mozilla Firefox" / "firefox.exe"
        self.edge = self.root / "Microsoft" / "Edge" / "Application" / "msedge.exe"
        for file in (self.ff, self.edge):
            file.parent.mkdir(parents=True)
            file.touch()
        for p in (patch.object(app, "PAGE", self.page),
                  patch.object(app.sys, "platform", "win32"),
                  patch.dict(app.os.environ, {"LOCALAPPDATA": str(self.root),
                                              "ProgramFiles": str(self.root)}, clear=True)):
            p.start()
            self.addCleanup(p.stop)
        self.popen = self.mock(app.subprocess, "Popen")
        self.thread = self.mock(app.threading, "Thread")

    def mock(self, target, attribute):
        p = patch.object(target, attribute)
        self.addCleanup(p.stop)
        return p.start()

    def test_opt_in(self):
        for args in ([], ["--dir"], ["10.1234/test"], ["--direct", "https://example.org"],
                     ["--direct", "10.1234/x?token=private"], ["--direct", "10.1234/../x"]):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                app.main(args)
        with patch.object(app.sys, "platform", "linux"), self.assertRaises(ValueError):
            app.launch_direct()
        self.page.unlink()
        with self.assertRaises(ValueError):
            app.launch_direct()
        self.popen.assert_not_called()
        self.assertEqual(list(self.temp.iterdir()), [])

    def test_firefox_and_cleanup(self):
        msg = app.launch_direct("https://doi.org/10.1234/A%26B?discard=me")
        self.assertIn("Firefox", msg)
        args = self.popen.call_args.args[0]
        self.assertEqual(args[0], str(self.ff))
        self.assertIn("-no-remote", args)
        self.assertIn("-wait-for-browser", args)
        self.assertEqual(args[-1], self.page.as_uri() + "#doi=10.1234%2FA%26B&mode=direct")
        profile = Path(args[args.index("-profile") + 1])
        self.assertEqual(profile.parent, self.temp)
        self.assertEqual((profile / "user.js").read_text(), 'user_pref("network.proxy.type", 0);\n')
        self.thread.return_value.start.assert_called_once()
        self.assertTrue(self.thread.call_args.kwargs["daemon"])
        self.popen.return_value.wait.assert_not_called()
        task = self.thread.call_args.kwargs
        task["target"](*task["args"])
        self.popen.return_value.wait.assert_called_once()
        self.assertFalse(profile.exists())

    def test_edge_fallback(self):
        self.popen.side_effect = [OSError("cannot start Firefox"), Mock()]
        with redirect_stdout(StringIO()):
            app.main(["--direct"])
        args = self.popen.call_args.args[0]
        self.assertEqual(args[0], str(self.edge))
        self.assertIn("--no-proxy-server", args)
        self.assertEqual(args[-1], self.page.as_uri() + "#mode=direct")
        profile, = self.temp.iterdir()
        self.assertIn("--user-data-dir=" + str(profile), args)
        self.assertFalse((profile / "user.js").exists())
        self.assertFalse(self.thread.call_args.kwargs["daemon"])

    def test_isolation_and_replacement(self):
        app.launch_direct()
        app.launch_direct()
        first, second = [call.kwargs["args"] for call in self.thread.call_args_list]
        self.assertNotEqual(first[1], second[1])
        first[1].rename(self.root / "moved")
        first[1].mkdir()
        sentinel = first[1] / "keep"
        sentinel.touch()
        app._on_exit(*first)
        self.assertTrue(sentinel.is_file())
        self.assertTrue(second[1].is_dir())

    def test_no_browsers(self):
        self.ff.unlink()
        self.edge.unlink()
        with self.assertRaises(ValueError):
            app.launch_direct()
        self.popen.assert_not_called()
        self.assertEqual(list(self.temp.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
