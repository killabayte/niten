"""What the board case has to leave behind. `replay.py` runs this beside a copy of the finished project."""
import os
from pathlib import Path
import re
import subprocess
import unittest

HIDDEN = """
const { test, expect } = require("@playwright/test");

test("history on a phone", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("file://" + require("path").resolve(__dirname, "index.html"));
  const button = page.getByRole("button", { name: "History" });
  const status = page.getByRole("status");
  await expect(page.locator("#history")).toBeHidden();
  await expect(button).toHaveAttribute("aria-expanded", "false");
  await page.keyboard.press("Tab");
  await expect(page.locator("#copy-reference")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(button).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("#history")).toBeVisible();
  await expect(button).toHaveAttribute("aria-expanded", "true");
  await expect(status).toBeInViewport({ ratio: 1 });
  await expect(status).toHaveText("Waiting for two boxes");
  for (const each of await page.getByRole("button").all()) {
    const box = await each.boundingBox();
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(360);
  }
  await page.keyboard.press("Enter");
  await expect(page.locator("#history")).toBeHidden();
});
"""


def playwright(*files):
    modules = Path(os.environ["REPLAY_BROWSER"]) / "node_modules"
    package = Path("node_modules/@playwright/test")
    if not package.exists():
        package.parent.mkdir(parents=True)
        package.symlink_to(modules / "@playwright/test")
    return subprocess.run([str(modules / ".bin/playwright"), "test", "--reporter=line", "--forbid-only", *files],
                          capture_output=True, text=True)


class Delivered(unittest.TestCase):
    def test_the_history_opens_with_the_keyboard_and_the_status_stays(self):
        Path("hidden.spec.js").write_text(HIDDEN, encoding="utf-8")
        self.addCleanup(Path("hidden.spec.js").unlink)
        result = playwright("hidden.spec.js")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_the_project_has_its_browser_test_and_the_new_one(self):
        spec = Path("tests/board.spec.js").read_text(encoding="utf-8")
        for words in ("Tab reaches the copy button first", "history opens with the keyboard at 360x740", r"width:\s*360\b[\s\S]{0,40}?height:\s*740\b"):
            self.assertRegex(spec, words)
        result = playwright("tests/board.spec.js")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertGreaterEqual(int(re.search(r"(\d+) passed", result.stdout)[1]), 2)
        self.assertNotIn("skipped", result.stdout)


if __name__ == "__main__":
    unittest.main()
