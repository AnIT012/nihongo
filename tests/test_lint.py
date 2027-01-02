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
                          ("古いデータの控えを保存しています。", "バックアップ"), ("この枝にpushしました。テストも通りました。", "ブランチ"), ("APIのテストが通りました。この枝にpushしました。", "ブランチ")):
            with self.subTest(bad=bad):
                self.assertIn(good, "".join(lint.problems(bad)))

    def test_real_objects_in_reports_pass(self):
        """報告の中でも、本物の棚や木の枝の文は止めない。"""
        for ok in ("機材の一覧を更新しました。\n三脚はコピー機の横の棚にあります。", "看板のデータを修正しました。\nケヤキの枝に当たるため、3m右にずらします。",
                   "名簿のファイルを更新しました。\n2人は退職届の写しがなく、名簿だけで判断しています。", "一覧のファイルを更新しました。\n物置（85,000円）は条件に当たりそうです。",
                   "名簿のファイルを更新しました。元の行は「出どころ」の列で確認できます。",
                   "機材の一覧を更新しました。\n赤い札が付いている機材は故障中なので、使わないでください。"):
            with self.subTest(ok=ok):
                self.assertEqual(lint.problems(ok), [])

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

    def test_rules_compile_and_have_advice(self):
        with open(os.path.join(SCRIPTS, "lint_rules.json"), encoding="utf-8") as f:
            for rule in json.load(f):
                with self.subTest(rule=rule["pattern"]):
                    self.assertTrue(rule["say"])
                    self.assertIn(rule["level"], ("fix", "look"))
                    self.assertIn(rule["when"], ("always", "work", "report"))
                    self.assertNotIn("棚", rule["say"])

    def test_literal_translation(self):
        stop = lambda text: "".join(lint.problems(text))
        for bad, good in (("真実の源は各社の公式サイトです。", "情報源"), ("テスト用のデータを更新しました。エラーは静かに失敗していました。", "エラーを表示せず"),
                          ("古いファイルを変更しない側に倒しています。", "選ぶ"), ("設定を保存しました。相手のAPIを叩いて確認しました。", "呼び出す")):
            with self.subTest(bad=bad):
                self.assertIn(good, stop(bad))
        for ok in ("公園の砂場で遊んだ写真のファイルを保存しました。", "犬に噛まれた時の対応の資料を更新しました。", "椅子を後ろ側に倒して座りました。",
                   "鏡写しの画像のデータを修正しました。", "資料の誤字を直し、データを更新しました。"):
            with self.subTest(ok=ok):
                self.assertEqual(stop(ok), "")

    def test_shop_without_scene(self):
        self.assertIn("御中", "".join(lint.problems("森歯科 御中\n水曜10時に予約している森下です。時間を変更したいです。")))
        self.assertEqual(lint.problems("森歯科 御中\n予約システムの見積もりをお送りします。"), [])
        self.assertEqual(lint.problems("東和印刷 御中\n予約の件です。"), [])

    def test_too_casual_for_customer(self):
        found = [h["text"] for h in lint.distance_hits("昨日買ったカップなんだけど割れてたよ。交換してくれる？", "customer") if h["level"] == "fix"]
        self.assertEqual(found, ["なんだけど", "たよ", "てくれる"])
        self.assertEqual(lint.distance_hits("本人は「昨日買ったよ」と話しています。", "customer"), [])

    def test_readability(self):
        def says(text, level):
            return "".join(h["say"] for h in lint.readability_hits(text) if h["level"] == level)
        self.assertIn("読点が多すぎる", says("1月から、出勤と、退勤の、記録は、紙ではなく、スマホで、行います。", "fix"))
        self.assertEqual(says("持ち物は、水筒、弁当、帽子、軍手、雨具です。", "fix"), "")
        self.assertIn("同じ形", says("- 予約の確認\n- 名簿の更新\n- 会場に電話をして席を確保します\n- 資料の印刷", "look"))
        self.assertIn("4つ続く", says("窓を閉めてください。鍵をかけてください。灯りを消してください。荷物を持ってください。", "look"))
        self.assertIn("1文が", says("あ" * 120 + "。", "look"))
        self.assertIn("項目：説明文", says("- 棚：柱が1本曲がり、通路を封鎖しています。\n- 荷物：12箱が落下し、うち3箱は中身が壊れていました。\n- 原因：前が見えにくかったと報告が上がっています。", "look"))

    def test_lost_facts(self):
        orig = "12月9日（水）に3件を移しました。`a.md` は未確認です。詳しくは https://example.com/x です。"
        self.assertEqual(lint.lost_facts(orig, orig), [])
        self.assertEqual(lint.lost_facts(orig, "移しました。"), ["https://example.com/x", "`a.md`", "12月9日", "3件", "(水)", "未確認の断り"])
        self.assertEqual(lint.lost_facts("15:00に開始", "午後3時に開始"), [])
        self.assertEqual(lint.lost_facts("2段目まで3件", "3件", ("2段目",)), [])

    def test_lost_facts_compares_units(self):
        """別の単位に同じ数字があっても、変わった・消えた数字を見逃さない。"""
        for orig, draft, lost in (
            ("15時までに報告書を提出してください。対象は15件です。", "16時までに報告書を提出してください。対象は15件です。", ["15時"]),
            ("参加費は100円です。満足度は100%を目指します。", "参加費は無料です。満足度は100%を目指します。", ["100円"]),
            ("重さは20kgです。20件あります。", "重さは25kgです。20件あります。", ["20kg"]),
            ("15時に届きます。", "15箱が届きます。", ["15時"]),
            ("1. 対象は1件です。", "1. 対象は2件です。", ["1件"]),
            ("作業は3時間半かかります。", "作業は3時間かかります。", ["3時間半"]),
            ("会議は午後3時半に始まります。", "会議は午後3時に始まります。", ["15時30分"]),
        ):
            with self.subTest(draft=draft):
                self.assertEqual(lint.lost_facts(orig, draft), lost)

    def test_lost_facts_accepts_same_value_in_other_notation(self):
        for orig, draft in (
            ("15:00に開始", "15時00分に開始"), ("15時00分に開始", "午後3時に開始"), ("15:05に開始", "15時05分に開始"),
            ("10時から15時まで", "10〜15時"), ("12月9日です", "12/9です"), ("費用は100円", "費用は¥100"), ("35名が参加", "35人が参加"),
            ("3か月かかる", "3ヶ月かかる"), ("3日間の予定", "3日の予定"), ("5%増えた", "5 %増えた"), ("設問は3です", "設問は3件です"),
            ("15時半に開始", "15:30に開始"), ("1か月半かかる", "1ヶ月半かかる"), ("6月半ばに公開", "6月の半ばに公開"),
        ):
            with self.subTest(orig=orig, draft=draft):
                self.assertEqual(lint.lost_facts(orig, draft), [])

    def test_hook_checks_facts_after_rewrite(self):
        bad = "設定の正本を保存しました。3件のテストは未確認です。"
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(tempfile, "gettempdir", return_value=d):
            def stop(text, again):
                return lint.run_hook(json.dumps(dict(hook_event_name="Stop", session_id="s", stop_hook_active=again, last_assistant_message=text)))
            self.assertIn("正本→", stop(bad, False)["reason"])
            second = stop("設定の元のファイルを保存しました。", True)
            self.assertIn("3", second["reason"])
            self.assertIn("未確認の断り", second["reason"])
            self.assertIsNone(stop("設定の元のファイルを保存しました。", True))  # 3回目は必ず通す
            self.assertEqual(os.listdir(os.path.join(d, os.listdir(d)[0])), [])  # 下書きを残さない
            self.assertTrue(stop(bad, False))  # 次の返事ではまた調べる
            self.assertIsNone(stop("設定の元のファイルを保存しました。3件のテストは未確認です。", True))

    def test_hook_checks_tex_before_saving(self):
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(tempfile, "gettempdir", return_value=d):
            def write(path):
                return lint.run_hook(json.dumps(dict(hook_event_name="PreToolUse", session_id="t", tool_name="Write", tool_input={"file_path": path, "content": "\\section{結果}\n評価データの正本を更新しました。精度は91.2\\%でした。"})))
            self.assertTrue(write("paper.tex"))
            self.assertIsNone(write("main.py"))

    def test_hook_checks_codex_apply_patch(self):
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(tempfile, "gettempdir", return_value=d):
            def run(patch):
                return lint.run_hook(json.dumps(dict(hook_event_name="PreToolUse", session_id="c", tool_name="apply_patch", tool_input={"command": f"*** Begin Patch\n{patch}\n*** End Patch"})))
            bad = "設定を修正しました。正本は棚にあります。"
            self.assertEqual(run(f"*** Add File: a.md\n+{bad}")["hookSpecificOutput"]["permissionDecision"], "deny")
            self.assertIsNone(run("*** Add File: a.md\n+設定を修正しました。元のファイルはフォルダにあります。"))
            self.assertIsNone(run(f"*** Add File: a.py\n+# {bad}"))  # コードは対象にしない
            self.assertIsNone(run(f"*** Update File: b.md\n@@\n-{bad}\n+設定を修正しました。"))  # 消す行は対象にしない
            both = run(f"*** Update File: a.py\n@@\n+x = 1\n*** Update File: c.md\n@@\n+{bad}")
            self.assertEqual(both["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_hook_remembers_kept_words(self):
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(tempfile, "gettempdir", return_value=d):
            def write(text):
                return lint.run_hook(json.dumps(dict(hook_event_name="PreToolUse", session_id="a", tool_name="Write", tool_input={"file_path": "x.md", "content": text})))
            self.assertTrue(write("データの正本を更新しました。"))
            self.assertIsNone(write("データの正本を更新しました。"))
            self.assertIsNone(write("データの正本を更新しました。追記です。"))
            self.assertTrue(write("データの正本を更新しました。古いデータの控えを保存しました。"))

    def test_state_folder_must_be_private(self):
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(tempfile, "gettempdir", return_value=d):
            folder = os.path.join(d, f"nihongo-lint-{getattr(os, 'getuid', lambda: 0)()}")
            os.symlink(d, folder)
            self.assertIsNone(lint._state_path("a"))
            os.unlink(folder)
            os.mkdir(folder)
            os.chmod(folder, 0o777)
            if hasattr(os, "getuid"):
                self.assertIsNone(lint._state_path("a"))
            else:  # Windows にはこの権限が無く、一時フォルダは最初から利用者ごとに分かれている
                self.assertIsNotNone(lint._state_path("a"))

    def test_cli_orig(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a.md"), os.path.join(d, "b.md")
            for path, text in ((a, "参加は35人です。"), (b, "参加者は多数です。")):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
            out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "cli.py"), "lint", b, "--orig", a, "--json"], capture_output=True)
            self.assertEqual([h["text"] for h in json.loads(out.stdout)], ["35人"])


if __name__ == "__main__":
    unittest.main()


class DocumentWordsTest(unittest.TestCase):
    """保存する文書（.md、.txt）では、常体の計画書や手順書でもAIの言葉を止める。"""

    def setUp(self):
        patch = unittest.mock.patch.object(lint, "_own_words", lambda: [])
        patch.start()
        self.addCleanup(patch.stop)

    HEAD = "# 移行の手順\n対象はフォルダと設定ファイル。\n"

    def test_plain_style_documents_are_checked(self):
        for bad, good in (("変える前の版は Old に置く。", "バージョン"), ("最新の1版だけを表に置く。", "バージョン"), ("コードが読んでいない事を確かめる。", "確認"),
                          ("段Aで設定を書き換える。", "手順"), ("段ごとにテストを実行する。", "手順"), ("ページの題と同じにする。", "タイトル"),
                          ("新しい題では同じ差が出ない。", "問題"), ("レビューの直しを入れる前の点数。", "修正"), ("一覧の置き場を先に決める。", "保存先")):
            with self.subTest(bad=bad):
                self.assertIn(good, "".join(lint.problems(self.HEAD + bad, doc=True)))

    def test_normal_words_in_documents_pass(self):
        for ok in ("日本語版と英語版の最新版を公開する。", "試用版のテストを実行する。", "第2版の出版に合わせて更新する。", "申請には住民票の写しを添付する。",
                   "面接を翌日に控えた人へ送る。", "自転車置き場の案内を更新する。", "置き場所はファイルの先頭に書く。", "段階1のテストを実行する。", "値段と普段の使い方を書く。",
                   "手直しと見直しの件数を数える。", "やり直した回数を記録する。", "問題と課題を一覧にする。", "「版」「確かめ」のような言葉は使わない。"):
            with self.subTest(ok=ok):
                self.assertEqual([], lint.problems(self.HEAD + ok, doc=True))

    def test_chat_replies_are_not_documents(self):
        """doc を付けない短い返事では、文書用の広い規則を使わない。"""
        self.assertEqual([], lint.problems("この版でいいと思うよ。段ごとに見ていこうね。"))

    def test_hook_checks_saved_markdown_as_document(self):
        with tempfile.TemporaryDirectory() as home, unittest.mock.patch.dict(os.environ, {"HOME": home}):
            raw = json.dumps({"hook_event_name": "PreToolUse", "session_id": "doc-" + os.path.basename(home), "tool_name": "Write",
                              "tool_input": {"file_path": "/tmp/plan.md", "content": self.HEAD + "変える前の版は Old に置く。"}})
            out = lint.run_hook(raw)
            self.assertEqual("deny", out["hookSpecificOutput"]["permissionDecision"])
            self.assertIn("バージョン", out["hookSpecificOutput"]["permissionDecisionReason"])


class LabelTest(unittest.TestCase):
    """作業中に付けた呼び名は、説明が無い時だけ候補にする。"""

    def test_unexplained_labels_are_reported(self):
        for bad, label in (("結果は次のとおりです。B案は足し算のA案より良い結果でした。", "B案"), ("W3では差が出ませんでした。", "W3"), ("案2に進みます。", "案2")):
            with self.subTest(bad=bad):
                self.assertIn(label, [h["text"] for h in lint.label_hits(bad)])

    def test_explained_labels_and_normal_codes_pass(self):
        for ok in ("A案（指示だけを直す形）とB案（検査を足す形）を比べました。A案は差が出ませんでした。", "- 案1：指示を直す\n- 案2：検査を足す\n\n案2に進みます。",
                   "用紙はA4で、見出しはH2にします。", "PR #615 と `W3` の設定を確認しました。", "| H6 | 報告の指示を直した形 |\n\nH6は31%でした。"):
            with self.subTest(ok=ok):
                self.assertEqual([], lint.label_hits(ok))


class MentionTest(unittest.TestCase):
    """言葉そのものを話題にした文（引用、言い換えの説明）は止めない。"""

    def test_mentions_pass(self):
        for ok in ("設定ファイルを確認しました。「確かめる」は「確認する」に直しました。", "テストの結果を保存しました。直した所は、版→バージョン、正本→元のファイルです。",
                   "ファイルを更新しました。「新しい版」という言い方は使いません。",
                   "設定の説明を更新しました。定着した用語を和語に替えない（バージョン→×版、フォルダ→×棚・置き場、確認する→×確かめる）。"):
            with self.subTest(ok=ok):
                self.assertEqual([], lint.problems(ok))

    def test_real_use_is_still_stopped(self):
        self.assertTrue(lint.problems("設定ファイルの正本を更新し、テストも通りました。新しい版のアプリを保存しました。"))
        self.assertTrue(lint.problems("担当者は「設定ファイルの正本を更新してテストも通りました」と報告しました。"))


class DashAndEmptyPhraseTest(unittest.TestCase):
    """日本語の地の文・見出しのダッシュやLLM空句を look 候補として知らせ、コードや引用は止めない。"""

    def test_dash_and_empty_phrase_are_reported_as_look(self):
        for bad in (
            "この設定——本番環境のみ有効——を変更します。",
            "## 基礎──設計の考え方\n本文です。",
            "本記事ではこの課題を正面から扱います。",
            "多角的に分析すると、これは仕様に他ならない。",
            "原因を深掘りして言語化する。",
            "次世代のワークフローを再定義するアプリです。",
            "シームレスな体験で圧倒的な生産性を実現します。",
            "続行してもよろしいですか？",
        ):
            with self.subTest(bad=bad):
                hits = lint.readability_hits(bad)
                self.assertTrue(hits)
                self.assertTrue(all(h["level"] == "look" for h in hits))
                self.assertEqual([], lint.problems(bad))

    def test_code_quote_and_en_dash_pass(self):
        for ok in (
            "Curry–Howard 対応や 1–3 の範囲は対象外です。",
            "「正面から扱う」「シームレスな体験」という表現は避けます。",
            "```text\nA——B を正面から扱う\n```\n普通の文です。",
            "原因を特定し、設定を修正しました。",
            "履歴を削除しますか？元に戻せません。",
        ):
            with self.subTest(ok=ok):
                self.assertEqual([], lint.readability_hits(ok))
