import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "nihongo", "scripts")
sys.path.insert(0, SCRIPTS)
import check_dialect  # noqa: E402
import cli  # noqa: E402


class DialectTest(unittest.TestCase):
    def say(self, text, scene=None):
        return [h["say"] for h in check_dialect.find(text, scene)]

    def test_unconditional(self):
        self.assertEqual(self.say("設定の棚にあるファイル"), ["フォルダ"])
        self.assertCountEqual(self.say("版の確かめを行います", "work"), ["バージョン", "確認"])

    def test_allow(self):
        for ok in ("本棚を買った。", "庭の枝を切った。", "自転車置き場の案内。", "控えめな色。", "見直しをした。", "`棚` という名前。", "> 棚の引用"):
            with self.subTest(ok=ok):
                self.assertEqual(self.say(ok, "work"), [])

    def test_context_and_scene(self):
        self.assertEqual(self.say("カレーの見本を見た。"), [])
        self.assertEqual(self.say("Web版と改訂版のファイルと設定。", "work"), [])
        self.assertEqual(self.say("設定ファイルの正本を更新した。"), ["元のファイル、原本"])
        self.assertEqual(self.say("明日直しますね。", "casual"), [])
        self.assertEqual(self.say("明日直します。", "work"), ["修正します"])

    def test_added_and_drift(self):
        self.assertEqual(check_dialect.added("棚の設定", "棚の設定です"), [])
        self.assertEqual(len(check_dialect.added("フォルダの設定", "棚の設定です")), 1)
        self.assertTrue(cli.check_profile_drift("予約の件です。", "森歯科 御中\n予約の件です。", [], scene="customer"))
        self.assertEqual(cli.check_profile_drift("森歯科 御中", "森歯科 御中\n予約の件です。", [], scene="customer"), [])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            for name, body in (("a.md", "フォルダの設定です。"), ("b.md", "棚の設定です。")):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write(body)
            run = lambda *a: subprocess.run([sys.executable, os.path.join(SCRIPTS, "cli.py"), *a], capture_output=True, cwd=d)
            self.assertIn("Tier1", run("diff", "a.md", "b.md", "--dialect", "claude").stdout.decode())
            self.assertIn("フォルダ", run("lint", "b.md", "--dialect", "claude", "--scene", "work").stdout.decode())


if __name__ == "__main__":
    unittest.main()
