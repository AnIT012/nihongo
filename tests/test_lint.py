import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

ROOT = os.path.join(os.path.dirname(__file__), "..")
SCRIPTS = os.path.join(ROOT, "nihongo", "scripts")
sys.path.insert(0, SCRIPTS)
import lint  # noqa: E402


class LintTest(unittest.TestCase):
    def setUp(self):
        patch = unittest.mock.patch.object(lint, "_own_words", lambda: [])
        patch.start()
        self.addCleanup(patch.stop)

    def test_report_words(self):
        for bad, good in (("設定ファイルの正本を更新し、テストも通りました。", "元のファイル"), ("新しい版のアプリを保存しました。", "バージョン"),
                          ("古いデータの控えを保存しています。", "バックアップ"), ("APIのテストが通りました。この枝にpushしました。", "ブランチ")):
            with self.subTest(bad=bad):
                self.assertIn(good, "".join(lint.problems(bad)))

    def test_normal_use_passes(self):
        for ok in ("改訂版と日本語版のファイルを保存しました。", "住民票の写しを資料に添付しました。", "自転車置き場の案内の資料を修正しました。",
                   "商品の棚の画像をページに掲載しました。", "料理の画像のデータです。夕飯のカレーを作りました。", "庭の枝を切る時期は冬です。",
                   "`正本.md` というファイルを保存しました。", "> 正本のファイルを保存しました。", "資料を直しました。ファイルを送ります。"):
            with self.subTest(ok=ok):
                self.assertEqual(lint.problems(ok), [])

    def test_distance(self):
        found = lambda text, scene: [h["text"] for h in lint.distance_hits(text, scene)]
        self.assertEqual(found("森歯科 御中\nお世話になっております。", "customer"), ["御中", "お世話になっております"])
        self.assertEqual(found("東和印刷 御中\nお世話になっております。何卒よろしくお願いいたします。", "b2b"), [])
        self.assertEqual(found("水曜10時に予約している森下です。キャンセルさせてください。", "customer"), [])
        self.assertEqual(found("ありがとうございます！先に入ってて", "casual"), [])
        self.assertEqual(found("遅れます。何卒ご了承ください。", "casual"), ["何卒"])
        self.assertEqual(found("了解っす。", "senior"), ["っす"])

    def test_cli(self):
        def run(text, *args):
            return subprocess.run([sys.executable, os.path.join(SCRIPTS, "cli.py"), "lint", *args], input=text.encode(), capture_output=True)
        out = run("森歯科 御中", "-", "--scene", "customer")
        self.assertEqual(out.returncode, 1)
        self.assertIn("御中", out.stdout.decode())
        self.assertEqual(run("森歯科 御中", "-").returncode, 0)
        self.assertEqual(run("", "無いファイル.md").returncode, 2)

    def test_hook_stops_once(self):
        bad = "設定の正本を保存しました。テストは未確認です。"

        def run(**data):
            return lint.run_hook(json.dumps(data))
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(tempfile, "gettempdir", return_value=d):
            write = dict(hook_event_name="PreToolUse", session_id="a", tool_name="Write", tool_input={"file_path": "x.md", "content": bad})
            self.assertEqual(run(**write)["hookSpecificOutput"]["permissionDecision"], "deny")
            self.assertIsNone(run(**write))
            self.assertIsNone(run(**{**write, "tool_input": {"file_path": "x.py", "content": bad}}))
            post = dict(hook_event_name="PreToolUse", session_id="a", tool_name="mcp__chat__post_message", tool_input={"text": bad})
            self.assertTrue(run(**post))
        stop = dict(hook_event_name="Stop", last_assistant_message=bad)
        self.assertEqual(run(**stop)["decision"], "block")
        self.assertIsNone(run(**stop, stop_hook_active=True))
        self.assertIsNone(lint.run_hook("壊れた入力"))


if __name__ == "__main__":
    unittest.main()
