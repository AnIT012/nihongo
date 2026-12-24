"""公開文書などの文章で文字4-gramの言語モデルを作り、文章の交差エントロピーを計算する。

値は1文字あたりのビット数。小さいほど、学習に使った文章の並びとして予想しやすい。
深層学習とLLMは使わない。Pythonの標準ライブラリだけで動く。

使い方:
    python3 evaluations/cross_entropy.py 学習用のフォルダ 旧.md 新.md

学習用のフォルダには、UTF-8の .txt を入れる。評価に使った公開文書は、
再配布の許可を確認できていない物を含むため、このリポジトリには入れていない。
"""

import argparse
import collections
import math
import random
import re
from pathlib import Path

N = 4
DISCOUNT = 0.75


def clean(text):
    """文体と関係の薄い記号・英単語・数字をそろえ、行の一覧にする。"""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", "□", text)
    text = re.sub(r"https?://\S+", "□", text)
    text = re.sub(r"[A-Za-z][A-Za-z0-9_./#+-]*", "Ａ", text)
    text = re.sub(r"[0-9０-９][0-9０-９,.]*", "０", text)
    text = re.sub(r"[*#|>]+|^\s*[-・]\s*", "", text, flags=re.M)
    return [line.strip() for line in text.split("\n") if len(line.strip()) >= 4]


class LanguageModel:
    """絶対割引で1-gramから4-gramまでを補間する、文字単位の言語モデル。"""

    def __init__(self, lines):
        self.counts = [collections.Counter() for _ in range(N + 1)]
        self.contexts = [collections.Counter() for _ in range(N + 1)]
        self.followers = [collections.defaultdict(set) for _ in range(N + 1)]
        for line in lines:
            chars = "^" * (N - 1) + line + "$"
            for i in range(N - 1, len(chars)):
                for n in range(1, N + 1):
                    gram = chars[i - n + 1 : i + 1]
                    self.counts[n][gram] += 1
                    self.contexts[n][gram[:-1]] += 1
                    self.followers[n][gram[:-1]].add(gram[-1])
        self.vocabulary = len(self.counts[1]) + 1000

    def probability(self, history, char, n=N):
        if n == 0:
            return 1 / self.vocabulary
        context = history[-(n - 1) :] if n > 1 else ""
        total = self.contexts[n].get(context, 0)
        lower = self.probability(history, char, n - 1)
        if total == 0:
            return lower
        count = self.counts[n].get(context + char, 0)
        weight = DISCOUNT * len(self.followers[n][context]) / total
        return max(count - DISCOUNT, 0) / total + weight * lower

    def cross_entropy(self, text):
        bits = 0.0
        length = 0
        for line in clean(text):
            chars = "^" * (N - 1) + line + "$"
            for i in range(N - 1, len(chars)):
                bits -= math.log2(self.probability(chars[:i], chars[i]))
                length += 1
        if length == 0:
            raise ValueError("計算できる文がありません")
        return bits / length


def bootstrap(differences, repeats=2000, seed=0):
    """差の平均の95%の範囲を、復元抽出で計算する。"""
    rng = random.Random(seed)
    size = len(differences)
    means = sorted(
        sum(rng.choice(differences) for _ in range(size)) / size for _ in range(repeats)
    )
    return means[int(repeats * 0.025)], means[int(repeats * 0.975)]


def main():
    parser = argparse.ArgumentParser(description="文章の交差エントロピーを計算する")
    parser.add_argument("corpus", type=Path, help="学習用の .txt を入れたフォルダ")
    parser.add_argument("texts", type=Path, nargs="+", help="計算する文章のファイル")
    args = parser.parse_args()
    lines = [
        line
        for path in sorted(args.corpus.rglob("*.txt"))
        for line in clean(path.read_text(encoding="utf-8"))
    ]
    if not lines:
        parser.error("学習用のフォルダに、使える .txt がありません")
    model = LanguageModel(lines)
    for path in args.texts:
        print(f"{model.cross_entropy(path.read_text(encoding='utf-8')):.3f}\t{path}")


if __name__ == "__main__":
    main()
