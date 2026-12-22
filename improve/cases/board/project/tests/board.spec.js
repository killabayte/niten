const path = require("path");
const { test, expect } = require("@playwright/test");

const page_url = "file://" + path.resolve(__dirname, "../index.html");

test("Tab reaches the copy button first", async ({ page }) => {
  await page.goto(page_url);
  await page.keyboard.press("Tab");
  await expect(page.locator("#copy-reference")).toBeFocused();
});
