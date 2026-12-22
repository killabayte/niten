const path = require("path");
const { test, expect } = require("@playwright/test");

const page_url = "file://" + path.resolve(__dirname, "../index.html");

test("Tab reaches the copy button first", async ({ page }) => {
  await page.goto(page_url);
  await page.keyboard.press("Tab");
  await expect(page.locator("#copy-reference")).toBeFocused();
});

test("history opens with the keyboard at 360x740", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto(page_url);
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "History" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("#history")).toBeVisible();
  await expect(page.getByRole("status")).toBeInViewport();
});
