![nihongo — AIの出力への手直しを減らそう。](docs/ogp.png)

# nihongo

[![公式サイト](https://img.shields.io/badge/site-anit012.github.io-111111?style=flat-square)](https://anit012.github.io/nihongo/)
[![v3.4.0](https://img.shields.io/badge/-v3.4.0-D7261E?style=flat-square)](CHANGELOG.md)
[![stars](https://img.shields.io/github/stars/AnIT012/nihongo?style=flat-square&labelColor=111111&color=D7261E)](https://github.com/AnIT012/nihongo/stargazers)
[![license](https://img.shields.io/badge/license-MIT-D7261E?style=flat-square&labelColor=111111&color=D7261E)](LICENSE)
[![works with](https://img.shields.io/badge/works_with-Claude_%7C_Antigravity_%7C_Codex_%7C_Cursor_%7C_ChatGPT_%7C_Muse_%7C_Hermes-D7261E?style=flat-square&labelColor=111111&color=D7261E)](#インストール)

AIが書く日本語の「過剰な敬語・直訳の言葉・意味のズレ」を減らし、自分の書き方も残せる日本語ガードです。外部依存ゼロ・データ送信なしで、普段のチャットから開発環境まで使えます。

> **禁止用途**：詐欺、フィッシング、なりすまし、相手を騙すための文には使わないでください。依頼に無い理由・約束・数字は書かず、発信者も偽りません。

## 4つの仕組み

| 機能 | 役割 | 目安サイズ・構成 |
|---|---|---|
| **Lite** | 普段の返事・雑談・短い報告を整える最小ルール | `ALWAYS.md` 約1,410字（7項目）／Web用 `WEB.md` 約1,460字 |
| **Full** | メール・ES・論文・技術記事・事故報告・アプリUI・LPなどを媒体の型に合わせる | `SKILL.md`＋場面別手引き `references/` 27本（該当1本のみ読込） |
| **Check** | 編集前後の日時・数字・「必ず」のズレやAI特有の言葉を0トークンで検出 | `nihongo-check` CLI（Python 3.10+ 標準ライブラリのみ、Hook / CI 対応） |
| **Personal** | 会話で直した癖を本人承認（HITL）で残し、複数端末でも共有 | `~/.nihongo/profile.md`（4場面＋NG管理）＋ローカル MCP `nihongo-mcp` |

## まず試す

**1. 公式サイトから 1 ファイル導入（いちばん簡単）**
[公式サイト（anit012.github.io/nihongo）](https://anit012.github.io/nihongo/) で `nihongo-setup.md` をダウンロードし、普段の ChatGPT / Claude / Claude Code / Cursor / Antigravity へ添付して送るだけです。

**2. Web・スマホの設定欄に貼る（コマンド不要）**
[nihongo/WEB.md](nihongo/WEB.md) をコピーし、ChatGPT の「カスタム指示」または Claude の「応答の好み」へ貼って保存します。

**3. Claude Code に入れる**
```bash
npx skills add AnIT012/nihongo -g -a claude-code
echo '@~/.claude/skills/nihongo/ALWAYS.md' >> ~/.claude/CLAUDE.md
```

## 使用例

### Slack の連絡を整える（スキル）

```text
【元のAI出力】
@channel お疲れさまです！
本日のデプロイについて共有させていただきます🚀
**結論**：本日18時のリリースは予定どおり実施します。
**背景**：昨日発見された決済画面の不具合は、すでに修正済みであり、ステージング環境での検証も完了しております。
**お願い**：18時〜18時30分の間は、本番環境への変更を控えていただけますと幸いです。
ご不明点等ございましたら、お気軽にスレッドにてお知らせください！引き続きよろしくお願いいたします🙏
```

```text
【nihongo 適用後】
@channel お疲れさまです！
本日18時のリリースは予定どおり実施します🚀

昨日見つかった決済画面の不具合は修正済みで、ステージング環境での検証も完了しています。

**18時〜18時30分は、本番環境への変更を控えてください。**

不明点があればスレッドでお知らせください。よろしくお願いします🙏
```

### 編集後の意味ズレを0トークンで止める（`nihongo-check git --hook`）

原文の「15時までに必ず確認してください。」が編集で「16時までに確認してください。」に変わった場合、AIを呼ばずにその場で検出して止めます。

```text
nihongo-check: 意味が変わった可能性がある箇所を検出しました（base: HEAD）
[docs/release.md] (4件)
- [数値・日時] 削除（原文のみ）: 15時 / 追加（編集後のみ）: 16時
- [確度・必須度] 「必須」表現が減少（1→0） / [程度・約束] 「必ず」が減少（1→0）
```

## インストール

<details>
<summary><b>Claude Code / Codex / Cursor</b></summary>

```bash
npx skills add AnIT012/nihongo -g
```

- **Claude Code**：`echo '@~/.claude/skills/nihongo/ALWAYS.md' >> ~/.claude/CLAUDE.md`（途中導入時は `/reload-skills`）
- **Codex**：`ALWAYS.md` の中身を `~/.codex/AGENTS.md`（またはプロジェクトの `AGENTS.md`）へ貼る
- **Cursor**：`ALWAYS.md` の中身を User Rules または `.cursor/rules/nihongo.mdc`（`alwaysApply: true`）へ貼る

</details>

<details>
<summary><b>Antigravity</b></summary>

[最新リリース](https://github.com/AnIT012/nihongo/releases/latest)の `nihongo-v3.4.0.zip` を展開するか、`nihongo/` フォルダを `~/.gemini/config/skills/nihongo/`（Windows は `%USERPROFILE%\.gemini\config\skills\nihongo\`）へ配置します。

```bash
git clone --depth 1 --branch v3.4.0 https://github.com/AnIT012/nihongo.git /tmp/nihongo-src
mkdir -p ~/.gemini/config/skills
cp -r /tmp/nihongo-src/nihongo ~/.gemini/config/skills/nihongo
```

Lite を毎回効かせる場合は `ALWAYS.md` の内容をユーザー共通ルールへ入れます。

</details>

<details>
<summary><b>Claude / ChatGPT アプリ（コマンド不要）</b></summary>

- **Web 版**：[nihongo/WEB.md](nihongo/WEB.md) を設定欄（カスタム指示／応答の好み）へ貼るだけで無料プランでも使えます。
- **Full（メール・資料・ES まで）**：[最新スキルZIP（nihongo.zip）](https://github.com/AnIT012/nihongo/releases/latest/download/nihongo.zip) を Claude の「設定 → 機能 → スキル」へアップロードするとスマホアプリにも同期されます（GitHub トップの「Download ZIP」は階層が異なるため不可）。

</details>

<details>
<summary><b>Muse / Hermes Agent</b></summary>

`nihongo/` フォルダを各ツールのスキル配置先へ置き、毎セッション読む指示欄（`AGENTS.md` 等）へ `ALWAYS.md` を入れることで動作報告をいただいています（Issue #15 等）。

</details>

更新は公式サイトの `nihongo-setup.md` を再度渡す（既存の `profile.md` は保持）か、`npx skills update nihongo -g` および `pip install --upgrade "git+https://github.com/AnIT012/nihongo.git@v3.4.0"` で行えます。

## CLI・Hook・MCP・個人ルール

開発環境での0トークン検査（`nihongo-check lint / diff / fix / git / doctor`）、Claude Code / Codex 用 Hook、GitHub Actions、承認制の個人ルール（`profile.md`・`inbox`・`nihongo-mcp`・クラウド同期フォルダ連携）の詳細手順は [docs/cli-mcp.md](docs/cli-mcp.md) にまとめています。

## 評価

v3.2 以降は AI 採点をやめ、決定論的な検査器と公開文書学習の 4-gram 言語モデル（交差エントロピー）で比較しています。v3.3.0 では未見ホールドアウト 8問を Gemini・Claude Opus・Claude Sonnet で同時生成し、`v3.2.1` および `yomiyasu 3.6.1` と比較しました（詳細は [evaluations/v3.3.md](evaluations/v3.3.md)、v3.2 の測定は [evaluations/v3.2.md](evaluations/v3.2.md)）。

| モデル（未見8問） | 指標 | `v3.2.1` | `yomiyasu 3.6.1` | **`v3.3.0`** |
|---|---|---:|---:|---:|
| **Claude Opus** | `nihongo lint`（fix/全） / `yomiyasu_lint` / 事実欠落 | 0/17 / 14 / 2 | 4/16 / 19 / 2 | **0/14 / 8 / 0*** |
| **Claude Sonnet** | `nihongo lint`（fix/全） / `yomiyasu_lint` / 事実欠落 | 0/16 / 16 / 0 | 5/16 / 8 / 2 | **0/8 / 3 / 0** |
| **Gemini** | `nihongo lint`（fix/全） / `yomiyasu_lint` / 事実欠落 | 0/14 / 3 / 1 | 2/14 / 4 / 2 | **0/11 / 1 / 0** |

※Opus `v3.3.0` の事実照合は `SD = 0.011` 表記の正規表現誤検出 1件のみで実質欠落 0件。Claude プール（16文書）の `yomiyasu_lint 3.6.1` は対 `v3.2.1` `-1.188*`、対 `yomiyasu 3.6.1` `-1.000*`（95% paired bootstrap CI で有意）。

## 変更履歴・注意事項・制作について

- **変更履歴**：[CHANGELOG.md](CHANGELOG.md)
- **注意事項**：スキル部分は AI が手順を読んで判断するため出力は毎回一定ではありません。`nihongo-check` の結果も「見直す候補」であり、最終的な数字・日付・固有名詞は送信前に目視で確認してください。
- **制作について**：Claude（Anthropic）と一緒に作りました。方針決定・ルール執筆・評価基準の設計は作者によるものです。MIT ライセンスで無料公開を続けています。役立ったら学生の開発環境維持として [OFUSE（100円〜・会員登録不要・任意）](https://ofuse.me/754edfb1) から応援してもらえると嬉しいです。
- **チーム・企業での導入相談**：自社専用ルールの設計や社内 AI 導入のご相談は [お問い合わせフォーム](https://docs.google.com/forms/d/e/1FAIpQLSdub3SihSvTguflQWWttOQUnLvWf_QerZ4r2SNfMO4tYD6ACg/viewform) または [X (@sincostansinhk)](https://x.com/sincostansinhk) の DM からご連絡ください。
- **ライセンス**：[MIT](LICENSE)
