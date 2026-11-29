import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


PAGE = Path(__file__).resolve().parents[1] / "docs" / "index.html"
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chrome")
if not CHROME:
    windows_chrome = Path(os.environ.get("ProgramFiles", "")) / "Google/Chrome/Application/chrome.exe"
    if windows_chrome.is_file():
        CHROME = str(windows_chrome)

BROWSER_TEST = """<output id="clipboard-result"></output><script>
(async () => {
  const el = id => document.getElementById(id);
  const click = async id => {
    el(id).click();
    await new Promise(resolve => setTimeout(resolve, 0));
  };
  const check = (ok, message) => { if (!ok) throw Error(message); };
  let clipboard = '';
  let allowApi = false;
  let allowFallback = false;
  Object.defineProperty(navigator, 'clipboard', {value: {writeText: async text => {
    if (!allowApi) throw Error('denied');
    clipboard = text;
  }}});
  document.execCommand = () => {
    if (allowFallback) clipboard = document.activeElement.value;
    return allowFallback;
  };
  try {
    const status = el('status-bar');
    const modal = el('dl-modal-file');
    const step = el('dl-modal-step');
    const full = buildSetupMarkdown(true);
    await click('btn-custom-dl');
    check(modal.textContent.includes('できません'), 'initial copy failure');
    check(step.querySelector('textarea').value === full, 'customized manual copy');
    await click('dl-modal-recopy');
    check(modal.textContent.includes('できません'), 'retry failure');

    allowFallback = true;
    await click('dl-modal-recopy');
    check(clipboard === full && modal.textContent.includes('コピーしました'), 'fallback retry');
    check(!step.querySelector('textarea'), 'stale manual copy after retry');
    await click('dl-modal-close');

    allowFallback = false;
    for (const [id, expected] of [
      ['btn-copy-chat', buildCompactChatRule(false)],
      ['btn-custom-copy', buildCompactChatRule(true)],
      ['btn-copy-npx', 'npx skills add AnIT012/nihongo'],
    ]) {
      await click(id);
      check(status.classList.contains('err-bar'), id + ' failure');
      check(status.querySelector('textarea').value === expected, id + ' manual text');
    }
    allowApi = true;
    await click('btn-copy-chat');
    check(clipboard === buildCompactChatRule(false), 'Clipboard API payload');
    check(status.textContent.includes('コピーしました') && !status.querySelector('textarea'), 'copy success');
    await click('btn-hero-dl');
    check(clipboard === buildSetupMarkdown(false) && modal.textContent.includes('コピーしました'), 'hero copy');
    await click('dl-modal-close');
    Object.defineProperty(navigator, 'userAgent', {value: 'Desktop Chrome'});
    let download = '';
    HTMLAnchorElement.prototype.click = function () { download = this.download; };
    await click('btn-quick-dl');
    check(download === 'nihongo-setup.md' && modal.textContent.includes('保存しました'), 'desktop download');
    el('clipboard-result').textContent = 'ok';
  } catch (e) {
    el('clipboard-result').textContent = String(e);
  }
})();
</script>"""


class TestPageClipboard(unittest.TestCase):
    @unittest.skipUnless(CHROME, "Chrome/Chromium が必要です")
    def test_copy_feedback_and_manual_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "test.html"
            page.write_text(PAGE.read_text(encoding="utf-8").replace("</body>", BROWSER_TEST + "</body>"),
                            encoding="utf-8")
            run = subprocess.run(
                [CHROME, "--headless", "--disable-gpu", "--disable-background-networking",
                 "--host-resolver-rules=MAP * ~NOTFOUND", "--user-agent=Twitter",
                 "--user-data-dir=" + str(Path(tmp) / "profile"), "--virtual-time-budget=2000",
                 "--dump-dom", page.as_uri()],
                capture_output=True, encoding="utf-8", errors="replace", timeout=30, check=True,
            )
            result = re.search(r'<output id="clipboard-result">([^<]*)</output>', run.stdout)
            self.assertIsNotNone(result, "ブラウザからテスト結果を取得できませんでした")
            self.assertEqual(result.group(1), "ok")
