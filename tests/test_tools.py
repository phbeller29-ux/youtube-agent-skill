"""Smoke tests for the skill scripts: python3 -m unittest discover tests"""
import json, os, subprocess, sys, tempfile, unittest

SKILLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills")
sys.path.insert(0, os.path.join(SKILLS, "yt-edit"))
from deadair import load  # noqa: E402

def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(SKILLS, script), *args],
                          capture_output=True, text=True, encoding="utf-8")

class Tools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def write(self, name, text):
        p = os.path.join(self.tmp, name)
        with open(p, "w", encoding="utf-8") as fh: fh.write(text)
        return p

    def test_whisper_json_list(self):
        p = self.write("t.json", json.dumps([{"start": 0, "end": 1, "text": "hi"}]))
        self.assertEqual(load(p), [(0.0, 1.0, "hi")])

    def test_vtt_ids_and_tags(self):
        p = self.write("t.vtt", "WEBVTT\n\nintro\n00:00.000 --> 00:04.000\n<00:00:00.400><c>hello</c> there\n\n"
                                "next\n00:05.000 --> 00:08.000\nsecond\n")
        self.assertEqual(load(p), [(0.0, 4.0, "hello there"), (5.0, 8.0, "second")])

    def test_deadair_zero_duration(self):
        p = self.write("z.srt", "1\n00:00:00,000 --> 00:00:00,000\nhi\n")
        self.assertEqual(run("yt-edit/deadair.py", p).returncode, 0)

    def test_title_file_after_thumb(self):
        p = self.write("titles.txt", "I tested 12 cameras for a year\n")
        r = run("yt-package/title.py", "--thumb", "AI RAN IT", p)
        self.assertEqual(r.returncode, 0)
        self.assertIn("12 cameras", r.stdout)

    def test_hookscore_missing_file_fails(self):
        self.assertEqual(run("yt-script/hookscore.py", os.path.join(self.tmp, "nope.txt")).returncode, 1)

    def test_retention_duration_first_and_missing_transcript(self):
        p = self.write("r.csv", "".join(f"{i * 10},{100 - i * 5}\n" for i in range(11)))
        self.assertEqual(run("yt-retention/retention.py", "--duration", "600", p).returncode, 0)
        r = run("yt-retention/retention.py", p, "--transcript", os.path.join(self.tmp, "nope.srt"))
        self.assertEqual(r.returncode, 1)

    def test_retention_number_formats_and_fraction(self):
        sys.path.insert(0, os.path.join(SKILLS, "yt-retention"))
        from retention import num
        self.assertEqual([num(x) for x in ["45.3", "45,3", "1,234", "1.234,5", "1,234.5", "0,25"]],
                         [45.3, 45.3, 1234, 1234.5, 1234.5, 0.25])
        frac = self.write("f.csv", "".join(f"{i / 10:.1f}\t{1 - i * 0.05:.2f}\n" for i in range(11)))
        pct = self.write("p.csv", "".join(f"{i * 10}\t{100 - i * 5}\n" for i in range(11)))
        a = json.loads(run("yt-retention/retention.py", frac, "--json").stdout)
        b = json.loads(run("yt-retention/retention.py", pct, "--json").stdout)
        self.assertEqual(a["hook_leak"], b["hook_leak"])
        de = self.write("de.csv", "Position;Zuschauer\n" + "".join(f"{i * 10};{100 - i * 5},5\n" for i in range(11)))
        self.assertEqual(json.loads(run("yt-retention/retention.py", de, "--json").stdout)["start"], 100.5)

    def test_vtt_rolling_captions_deduped(self):
        p = self.write("r.vtt", "WEBVTT\n\n00:00.000 --> 00:02.000\nfirst line\n\n"
                                "00:02.000 --> 00:04.000\nfirst line\nsecond line\n")
        self.assertEqual(load(p), [(0.0, 2.0, "first line"), (2.0, 4.0, "second line")])

    def test_swipe_string_views(self):
        vids = [{"channel": "A", "title": "t", "views": v} for v in ["1,000", "2.000", 3000, "40,000"]]
        r = run("yt-viral/swipe.py", self.write("s.json", json.dumps(vids)), "--json")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout)["outliers"][0]["views"], 40000)

    def test_hookscore_dollar_amount(self):
        sys.path.insert(0, os.path.join(SKILLS, "yt-script"))
        from hookscore import CONCRETE
        self.assertEqual(CONCRETE.search("save $1,200 a year").group(), "$1,200")

if __name__ == "__main__":
    unittest.main()
