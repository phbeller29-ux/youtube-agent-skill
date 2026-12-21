"""An option given as the last argument, with no value after it, must not crash the CLI."""
import os, subprocess, sys, tempfile, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills")
CASES = [
    ("yt-viral/swipe.py", "--min"),
    ("yt-script/hookscore.py", "--hook"),
    ("yt-chapters/chapters.py", "--target"),
    ("yt-package/title.py", "--thumb"),
    ("yt-package/title.py", "--title"),
    ("yt-retention/retention.py", "--transcript"),
    ("yt-edit/deadair.py", "--floor"),
]


def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(ROOT, script), *args],
                          capture_output=True, text=True, timeout=30)


class MissingOptionValue(unittest.TestCase):
    def test_trailing_option_without_value(self):
        for script, opt in CASES:
            with self.subTest(script=script, opt=opt):
                self.assertNotIn("Traceback", run(script, opt).stderr)

    def test_retention_duration_without_value(self):
        # --duration is only read after the csv loads, so give it a real one
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
            f.write("time,pct\n" + "".join(f"{i * 10},{100 - i * 3}\n" for i in range(12)))
        try:
            self.assertNotIn("Traceback", run("yt-retention/retention.py", f.name, "--duration").stderr)
        finally:
            os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
