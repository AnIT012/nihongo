"""公式サイトに埋め込んだルールが、nihongo/WEB.md と同じ文であることを確認する。"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PageRulesTest(unittest.TestCase):
    def test_embedded_rules_match_web_md(self):
        rules = re.findall(r"^\d+\. \*\*.*$", (ROOT / "nihongo" / "WEB.md").read_text(encoding="utf-8"), re.M)
        page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(len(rules), 8)
        for rule in rules:
            self.assertIn("'" + rule + "',", page)


if __name__ == "__main__":
    unittest.main()
