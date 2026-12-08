import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { expect, test, type Page } from "@playwright/test";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const SCREENSHOT_DIR = path.resolve(__dirname, "../../../docs/screenshots/phase8");
const BASE_URL = process.env.E2E_BASE_URL || "http://127.0.0.1:3000";

const TINY_PNG_BASE64 =
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";

async function dispatchFileDrop(
  page: Page,
  selector: string,
  files: Array<{ name: string; mimeType: string; bytes: number[] }>,
) {
  await page.evaluate(
    ({ targetSelector, fileSpecs }) => {
      const target = document.querySelector(targetSelector);
      if (!target) throw new Error(`Dropzone not found: ${targetSelector}`);
      const dt = new DataTransfer();
      for (const spec of fileSpecs) {
        const uint8 = new Uint8Array(spec.bytes);
        const file = new File([uint8], spec.name, { type: spec.mimeType });
        dt.items.add(file);
      }
      target.dispatchEvent(new DragEvent("dragenter", { bubbles: true, cancelable: true, dataTransfer: dt }));
      target.dispatchEvent(new DragEvent("dragover", { bubbles: true, cancelable: true, dataTransfer: dt }));
      target.dispatchEvent(new DragEvent("drop", { bubbles: true, cancelable: true, dataTransfer: dt }));
    },
    { targetSelector: selector, fileSpecs: files },
  );
}

test.describe("Drag-and-Drop Evidence Upload", () => {
  test.beforeAll(() => {
    fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  });

  test("supports drag-and-drop, validation, removal, fixtures, mobile, and dark mode", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 960 });
    await page.goto(`${BASE_URL}/investigate`, { waitUntil: "networkidle" });

    const dropzone = page.getByTestId("evidence-dropzone");
    await expect(dropzone).toBeVisible();
    await expect(dropzone).toContainText("Drag and drop equipment photos");
    await expect(dropzone).toContainText("JPEG, PNG, WebP · Max 10 MB per image · Up to 6 images");

    // 1. Empty dropzone screenshot (Light Mode)
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "dropzone-empty.png"), fullPage: false });

    // 2. Active drag-over state screenshot
    await page.evaluate(() => {
      const target = document.querySelector('[data-testid="evidence-dropzone"]');
      if (!target) throw new Error("Dropzone not found");
      const dt = new DataTransfer();
      target.dispatchEvent(new DragEvent("dragenter", { bubbles: true, cancelable: true, dataTransfer: dt }));
      target.dispatchEvent(new DragEvent("dragover", { bubbles: true, cancelable: true, dataTransfer: dt }));
    });
    await expect(dropzone).toHaveAttribute("data-drag-active", "true");
    await expect(dropzone).toContainText("Drop your photos here");
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "dropzone-dragover.png"), fullPage: false });

    await page.evaluate(() => {
      const target = document.querySelector('[data-testid="evidence-dropzone"]');
      target?.dispatchEvent(new DragEvent("dragleave", { bubbles: true, cancelable: true }));
    });
    await expect(dropzone).toHaveAttribute("data-drag-active", "false");

    // 3. Drop mixed valid (PNG + WebP) + invalid (PDF + HEIC) -> valid retained, HEIC tip shown
    const pngBytes = Array.from(Buffer.from(TINY_PNG_BASE64, "base64"));
    await dispatchFileDrop(page, '[data-testid="evidence-dropzone"]', [
      { name: "chiller-nameplate.png", mimeType: "image/png", bytes: pngBytes },
      { name: "panel-view.webp", mimeType: "image/webp", bytes: pngBytes },
      { name: "manual.pdf", mimeType: "application/pdf", bytes: [37, 80, 68, 70] },
      { name: "iphone_photo.heic", mimeType: "image/heic", bytes: [0, 0, 0, 24] },
    ]);

    const attachedList = page.getByTestId("attached-evidence-list");
    await expect(attachedList).toBeVisible();
    await expect(attachedList).toContainText("Attached Evidence (2/6)");
    await expect(attachedList).toContainText("chiller-nameplate.png");
    await expect(attachedList).toContainText("panel-view.webp");
    await expect(attachedList).toContainText("Ready");
    await expect(page.getByText('"manual.pdf" is not supported.')).toBeVisible();
    await expect(page.getByText(/Most Compatible \(JPEG\)/)).toBeVisible();
    await expect(page.getByRole("button", { name: "Upload Photos" })).toBeVisible();
    await expect(page.getByLabel("Retake chiller-nameplate.png")).toBeVisible();

    // 4. Reject oversized (>10 MB) file via DataTransfer
    await page.evaluate(() => {
      const target = document.querySelector('[data-testid="evidence-dropzone"]');
      if (!target) throw new Error("Dropzone not found");
      const dt = new DataTransfer();
      const big = new File([new Uint8Array(10 * 1024 * 1024 + 64)], "huge-scan.png", {
        type: "image/png",
      });
      dt.items.add(big);
      target.dispatchEvent(new DragEvent("drop", { bubbles: true, cancelable: true, dataTransfer: dt }));
    });
    await expect(page.getByText('"huge-scan.png" exceeds the 10 MB limit.')).toBeVisible();

    // 5. Screenshot of attached previews
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "dropzone-previews.png"), fullPage: false });

    // 6. Individual remove works
    await page.getByRole("button", { name: "Remove panel-view.webp" }).click();
    await expect(attachedList).toContainText("Attached Evidence (1/6)");
    await expect(attachedList).not.toContainText("panel-view.webp");

    // 7. Attach Demo Site Fixture still works into unified queue
    const attachFixtureBtn = page.getByRole("button", { name: "Attach Fixture" });
    await expect(attachFixtureBtn).toBeVisible();
    await attachFixtureBtn.click();
    await expect(attachedList).toContainText("Attached Evidence (2/6)");

    // 8. Dark mode screenshot
    await page.getByRole("button", { name: "Dark theme", exact: true }).click();
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "dropzone-dark.png"), fullPage: false });

    // 9. Multi-viewport responsive check (320, 375, 390, 768, 1024, 1440, 1920)
    await page.getByRole("button", { name: "Light theme", exact: true }).click();
    for (const width of [320, 375, 390, 768, 1024, 1440, 1920]) {
      await page.setViewportSize({ width, height: 844 });
      await page.waitForTimeout(100);
      const hasOverflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth + 1,
      );
      expect(hasOverflow).toBe(false);
    }
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(150);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "dropzone-mobile.png"), fullPage: false });
  });
});
