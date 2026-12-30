# CLI・Hook・MCP・個人ルール（Personal）詳細ガイド

普段使いの方は [README.md](../README.md) の手順（1ファイル導入または Web 版コピー）だけで始められます。ここでは、開発環境で0トークン自動検査や個人ルールの共有まで自動化したい方向けのコマンドと設定をまとめています。

Python 3.10+ の標準ライブラリだけで動き、追加の依存パッケージは不要です。データは端末内または本人所有のクラウド同期フォルダにのみ保存します。

## 自動チェッカー（`nihongo-check`）

```bash
pip install "git+https://github.com/AnIT012/nihongo.git@v3.3.1"
```

インストールせずに直接実行したい場合は、スキル内の `nihongo/scripts/cli.py` を Python（Windows は `python`、macOS/Linux は `python3`）で実行できます。

| コマンド | できること |
|---|---|
| `nihongo-check lint <file> [--doc] [--hook]` | AIが使いがちな直訳語・たとえ・読点過多・箇条書き崩れを0トークンで検出する |
| `nihongo-check diff <orig> <draft> [--request <req>] [--profile <path>\|--auto-profile] [--scene formal] [--json]` | 原文と直した文を比べ、意味のズレやプロフィール違反の候補を出す |
| `nihongo-check fix <orig> <draft> <out> [--request <req>] [--no-trim-commas] [--fail-on-remaining]` | 意味が変わった文を原文に戻し、要らない読点を外す |
| `nihongo-check git [--base HEAD] [--staged] [--ext .md,.txt] [--request <req>] [--profile <path>\|--auto-profile] [--scene formal] [--hook] [--json]` | git の変更差分（Markdown・テキスト）をまとめて確認する |
| `nihongo-check doctor [--json]` | 導入状況・`profile.md`（2層）・MCP 接続・クラウド同期フォルダをまとめて診断する |

### Hook・GitHub Actions 設定例

そのまま使える設定例を `examples/hooks/` に置いています。

- **Claude Code Hook（意味ズレ検査）**：[examples/hooks/claude-code-hook.json](../examples/hooks/claude-code-hook.json) — `PostToolUse`（`Edit|Write`）で0トークン実行し、意味のズレ候補があれば終了コード `2` で通知します。
- **Claude Code Hook（AIの言葉の検査）**：[examples/hooks/claude-code-lint-hook.json](../examples/hooks/claude-code-lint-hook.json) — `.md`・`.txt`・`.tex` を保存する前（`PreToolUse`）と返事の終わり（`Stop`）に `nihongo-check lint --hook` を実行し、「正本」「版」「確かめ」などの言葉があれば止めて書き直させます。
- **Codex Hook（AIの言葉の検査）**：[examples/hooks/codex-lint-hook.json](../examples/hooks/codex-lint-hook.json) — `~/.codex/hooks.json` に保存すると Claude Code と同じ検査が動きます（初回は Codex 側でフック内容を許可してください）。
- **GitHub Actions**：[examples/hooks/github-actions-docs-check.yml](../examples/hooks/github-actions-docs-check.yml) — PR で変更した Markdown ファイルに意図しない意味のズレがないか自動で確認します。

## 個人ルール（Personal：`~/.nihongo/profile.md`）

自分の名前で出す文（LINE・Slack・メール・SNS など）を自分の書き方に寄せる仕組みです。ホーム配下の `~/.nihongo/profile.md`（または Dropbox / Google Drive 等の同期フォルダ、作業フォルダ専用の `.nihongo/profile.md`）に、4つの箱と「絶対に言わない表現」に分けて保存します。

```markdown
## [common]
- 結論を1文目に書く
- 絶対に言わない表現：〜させていただきます / ご査収のほど

## [casual]
- 一人称：僕
- 友達への返事は短めに返す

## [work]
- 了解の返事は「了解です」にする

## [formal]
- 一人称：私
- 先生・社外向けは標準的な敬語を保つ
```

- 会話の中で言い回しを直した時だけ末尾で1行確認し、本人が OK した内容だけ追記します（裏で勝手に書き換えません）。
- `[casual]` の癖は `[formal]` には持ち込みません。
- メールアドレス・電話番号・APIキー等は自動ブロックします。実名・住所・社名などの個人情報も記録しません。
- 自分が送った文を3〜5通貼って「私の書き方を覚えて」と頼み、まとめて作ることもできます。

## HITL 受信箱（`inbox`）と MCP 連携（`nihongo-mcp`）

「候補の収集は自動、反映は本人承認（HITL）」の受信箱とローカル MCP サーバーを用意しています。

- **受信箱（`~/.nihongo/inbox.jsonl`）**：`propose` は追記候補を溜めるだけで、`profile.md` 本体は書き換えません。
- **本人承認（HITL）**：承認した候補だけが `profile.md` へ反映されます。個人情報ブロックと `[formal]` 場面ガード付きです。
- **MCP サーバー（`nihongo-mcp`）**：`get_profile`・`propose_profile_entry`・`list_inbox`・`review_inbox_entry`（`confirmed_by_user: true` 必須、`--strict-hitl` で CLI 限定承認も可）・`remove_profile_forbidden`・`check_meaning_diff` を提供します。チャットで「今のルール見せて」「承認待ちある？」と聞くだけで確認・承認・削除まで完結します。設定例は [examples/mcp/](../examples/mcp/) にあります。

| コマンド（手動操作したい時だけ） | できること |
|---|---|
| `nihongo-mcp init --target all [--home <同期フォルダ>]` | 導入済みの AI アプリへ自動登録する（`--detect-sync` でクラウド同期フォルダを検出、`--home` の保存先は `~/.nihongo/config.json` へ自動統一） |
| `nihongo-mcp init --target all --remove` | 他の MCP サーバー設定を残したまま `nihongo` の登録だけを解除する |
| `nihongo-check inbox list` / `review` | 承認待ち候補の一覧表示、またはターミナルからの対話承認・却下（`--strict-hitl` 運用時） |
| `nihongo-check inbox propose` / `approve` / `reject` | 候補の手動追加・ID指定での承認（`--dry-run` 対応）・却下 |
| `nihongo-check profile show [--scene formal] [--project <dir>]` | 現在の `profile.md`（作業フォルダの `.nihongo/profile.md` 2層マージ対応）と保留件数を表示する |
| `nihongo-check profile init [--project] [--force]` | グローバルまたは作業フォルダ専用の `profile.md` 雛形を作成する |
| `nihongo-mcp` | stdio 経由のローカル MCP サーバーを起動する |
