"""書いた文を1つだけ読み、直訳っぽい和語と、相手に合わない敬語・崩しを探す（AIは呼ばない）。

言葉：開発の話の「枝」、仕事の報告の「正本」など、前後の文から用語だと分かる物だけを挙げる。
距離感：--scene で相手を指定した時だけ、丁寧すぎる言葉と、くだけすぎた言葉を候補に出す。
      正しい使い方もあるので、書き換えはしない。
フック：保存・投稿の前（PreToolUse）と返事の終わり（Stop）に、言葉だけを1回調べる。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile

try:
    from . import claude_go
except ImportError:
    import claude_go

_HERE = os.path.dirname(os.path.abspath(__file__))
_WORK_RE = re.compile(
    r"ファイル|フォルダ|テスト|試験|設定|不具合|エラー|バグ|アプリ|プログラム|コード|データ|資料|文書|スライド|スキル|ルール|トークン"
    r"|バックアップ|集計|原稿|画面|ページ|リンク|更新|保存|実行|検証|未確認|対応|承認|締切|メモリ|ログ|フック|[A-Za-z0-9_-]+\.(?:md|json|py|js|ts|csv|pdf|xlsx)")
_REPORT_RE = re.compile(r"ました|ません|ています|済みです|未確認です|見込みです|予定です")

_LOW = (("(?<=[ぁ-んァ-ヶ一-龠])っす(?=[。！!？?、\\s]|$)", "くだけた語尾"), ("(?<=[ぁ-んァ-ヶ一-龠。！!？?])[wｗ]+(?=[。、\\s]|$)", "「w」"),
        ("[\U0001F300-\U0001FAFF]", "絵文字"))
_ORG = (("御中", "普段の連絡なら「〇〇様」か宛名なし。事務の窓口への改まった依頼なら可"), ("平素(?:は|より)", "取引先向けの挨拶"),
        ("ご査収", "取引先向けの言葉"), ("貴社|貴院|貴店", "普段の連絡なら「そちら」か名前"))
SCENES = {
    "b2b": _LOW, "formal": _LOW, "public": _LOW,
    "customer": _ORG + (("お世話になって(?:おり|い)ます", "名乗りと予約の情報から始める"), ("何卒", "普段の連絡なら「よろしくお願いします」。お詫びや交渉なら可"),
                        ("存じます", "です・ますで足りる"), ("させていただきたく", "「〜したいです」「〜をお願いします」")) + _LOW,
    "senior": _ORG + _LOW,
    "work": _ORG + (("存じます", "社内では「思います」"), ("させていただきたく", "社内では「〜します」「〜したいです」")),
    "casual": (("お世話になって(?:おり|い)ます", "友達や家族には使わない"), ("恐れ入りますが", "友達や家族には使わない"), ("何卒", "友達や家族には使わない"),
               ("幸いです", "友達や家族には使わない"), ("存じます", "友達や家族には使わない"),
               ("(?<!ありがとう)(?<!おめでとう)ございます|いたします", "友達や家族には使わない")),
}
_ADVICE = ("一語だけを置き換えず、その文を意味から書き直してください。数字、条件、名前、確認の範囲は変えません。"
           "引用、固有の名前、物そのものを指す言葉なら、そのままにします。")
_TEXT_KEYS = ("content", "new_string", "text", "body", "message", "markdown")
_POST_RE = re.compile(r"(?:post|send|reply|create|update|add)\w*(?:message|comment|reply|draft|page|doc)", re.I)


def is_report(text: str) -> bool:
    """仕事の報告か。仕事の言葉が2種類以上あり（長い文では500字に1つ以上）、結果や状態を述べている。"""
    found = [m.group(0) for m in _WORK_RE.finditer(text)]
    return bool(_REPORT_RE.search(text)) and len(set(found)) >= 2 and len(found) * 500 >= len(text)


def _own_words() -> list[dict]:
    """本人が ~/.nihongo/words.json に足した言葉。読めなければ使わない。"""
    path = os.path.expanduser("~/.nihongo/words.json")
    try:
        return claude_go.load_rules(path) if os.path.isfile(path) else []
    except (OSError, ValueError, KeyError, re.error):
        return []


def word_hits(text: str) -> list[dict]:
    hits = claude_go.find(text, claude_go.load_rules()) if claude_go.is_dev_text(text) else []
    if is_report(text):
        hits += claude_go.find(text, claude_go.load_rules(os.path.join(_HERE, "work_words.json")) + _own_words())
    hits += claude_go.find(text, claude_go.load_rules(os.path.join(_HERE, "always_words.json")))
    seen: set[tuple] = set()
    return [h for h in sorted(hits, key=lambda h: h["line"])
            if (h["line"], h["text"]) not in seen and not seen.add((h["line"], h["text"]))]


def distance_hits(text: str, scene: str) -> list[dict]:
    rules = [{"_re": re.compile(p), "_keep": None, "say": say, "level": "look"} for p, say in SCENES[scene]]
    return claude_go.find(text, rules)


def problems(text: str) -> list[str]:
    return list(dict.fromkeys(f"「{h['text']}」→「{h['say']}」" for h in word_hits(text) if h["level"] == "fix"))[:12]


def _first_time(*key: str) -> bool:
    """同じ所で止めるのは1回だけ。記録できない時は止めない。"""
    name = hashlib.sha256(json.dumps(key).encode()).hexdigest()[:24]
    folder = os.path.join(tempfile.gettempdir(), "nihongo-lint-" + str(getattr(os, "getuid", lambda: 0)()))
    try:
        os.makedirs(folder, mode=0o700, exist_ok=True)
        os.close(os.open(os.path.join(folder, name), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        return True
    except OSError:
        return False


def _tool_text(name: str, data: dict) -> tuple[str, str]:
    target = str(data.get("file_path") or "")
    if name in ("Write", "Edit"):
        if not target.lower().endswith((".md", ".txt")):
            return "", ""
    elif not _POST_RE.search(name):
        return "", ""
    text = "\n".join(str(data[k]) for k in _TEXT_KEYS if isinstance(data.get(k), str))
    # 投稿には行き先が無いことがあるので、本文も見分けに使う
    return text, target or name + text


def run_hook(raw: str) -> dict | None:
    """フックの入力（JSON）を受け取り、返す JSON を作る。エラーの時は何も言わずに通す。"""
    try:
        data = json.loads(raw)
        event = data.get("hook_event_name")
        if event == "PreToolUse":
            text, target = _tool_text(str(data.get("tool_name", "")), data.get("tool_input") or {})
            found = problems(text) if text else []
            if found and _first_time(str(data.get("session_id", "")), target):
                return {"hookSpecificOutput": {
                    "hookEventName": event, "permissionDecision": "deny",
                    "permissionDecisionReason": "（nihongo-check）まだ保存・投稿していません。普段の用語に変更する所："
                                                + "、".join(found) + "。" + _ADVICE + "修正後に、もう一度実行してください。"}}
        elif event == "Stop" and not data.get("stop_hook_active"):
            found = problems(str(data.get("last_assistant_message") or ""))
            if found:
                return {"decision": "block", "reason": "（nihongo-check）普段の用語に変更する所：" + "、".join(found) + "。"
                        + _ADVICE + "修正した返事だけを、経過を書かずに出力してください。"}
    except Exception:  # フックの不具合で作業を止めない
        return None
    return None
