import { expect, test } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../../..");
const SHOTS_DIR = path.join(REPO_ROOT, "docs/screenshots/site-intelligence-redesign");

const RESPONSIVE_WIDTHS = [
  { name: "mobile-320", width: 320, height: 740 },
  { name: "mobile-375", width: 375, height: 812 },
  { name: "mobile-390", width: 390, height: 844 },
  { name: "mobile-430", width: 430, height: 932 },
  { name: "tablet-768", width: 768, height: 1024 },
  { name: "desktop-1024", width: 1024, height: 768 },
  { name: "desktop-1440", width: 1440, height: 900 },
  { name: "desktop-1920", width: 1920, height: 1080 },
];

test.describe("Site Intelligence Redesign Regression & Screenshots", () => {
  test("verifies all APEX & MERIDIAN floors, interactive zones, search, zoom, source modal, themes, and responsive widths", async ({
    page,
  }) => {
    const consoleErrors: string[] = [];
    const failedResponses: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("response", (res) => {
      if (res.status() >= 400 && !res.url().includes("favicon")) {
        failedResponses.push(`${res.status()} ${res.url()}`);
      }
    });

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/site-intelligence", { waitUntil: "networkidle" });

    // Ensure Light theme is active first
    await page.getByLabel("Light theme").click();
    await expect(page.getByText("Synthetic logical zone map — not to scale")).toBeVisible();

    // 1. Project APEX — Floor 1
    await expect(page.getByRole("tab", { name: /Floor 1/ })).toBeVisible();
    await page.screenshot({
      path: path.join(SHOTS_DIR, "apex-floor-1-light.png"),
      fullPage: true,
    });

    // Interactive zone click on map (LOC-F1-STOR)
    await page.getByRole("button", { name: /Equipment Storage \(LOC-F1-STOR\)/ }).click();
    await expect(page.getByRole("heading", { name: "Equipment Storage" })).toBeVisible();
    await expect(page.getByText(/No planned equipment assigned to this zone/)).toBeVisible();

    // 2. Project APEX — Floor 2 + Selected zone details
    await page.getByRole("tab", { name: /Floor 2/ }).click();
    await expect(page.getByRole("button", { name: /Data Hall A \(LOC-F2-HALL-A\)/ })).toBeVisible();
    await page.screenshot({
      path: path.join(SHOTS_DIR, "apex-floor-2.png"),
      fullPage: true,
    });

    // Click Cooling Corridor in directory and check details
    await page.getByRole("button", { name: /Cooling Corridor/ }).first().click();
    await expect(page.getByRole("heading", { name: "Cooling Corridor" })).toBeVisible();
    await expect(page.getByText("APEX-CRAH-301").first()).toBeVisible();
    await page.screenshot({
      path: path.join(SHOTS_DIR, "selected-zone-details.png"),
      fullPage: true,
    });

    // 3. Project APEX — Floor 3
    await page.getByRole("tab", { name: /Floor 3/ }).click();
    await expect(page.getByRole("button", { name: /UPS Room \(LOC-F3-UPS\)/ })).toBeVisible();
    await page.screenshot({
      path: path.join(SHOTS_DIR, "apex-floor-3.png"),
      fullPage: true,
    });

    // 4. Project APEX — Floor 4
    await page.getByRole("tab", { name: /Floor 4/ }).click();
    await expect(page.getByRole("button", { name: /Plant Room B \(LOC-F4-PR-B\)/ })).toBeVisible();
    await page.screenshot({
      path: path.join(SHOTS_DIR, "apex-floor-4.png"),
      fullPage: true,
    });

    // 5. Zoom controls & Search
    await page.getByLabel("Zoom in map").click();
    await expect(page.getByText("Zoom: 115%")).toBeVisible();
    await page.getByLabel("Reset map zoom").click();
    await expect(page.getByText("Zoom: 100%")).toBeVisible();

    const searchInput = page.getByLabel("Search zones");
    await searchInput.fill("QR-APEX-F1-RECV");
    await expect(page.getByRole("button", { name: /Receiving Bay/ }).first()).toBeVisible();
    await searchInput.fill("");

    // 6. Original Source Plan Modal (authoritative SVG preserved & loads cleanly)
    await page.getByRole("button", { name: /View Source Plan/ }).click();
    const sourceImg = page.locator('img[alt*="Original source floor plan"]');
    await expect(sourceImg).toBeVisible();
    const naturalWidth = await sourceImg.evaluate((el: HTMLImageElement) => el.naturalWidth);
    expect(naturalWidth, "Original source SVG should render with naturalWidth > 0").toBeGreaterThan(0);
    await page.getByLabel("Close source plan preview").click();

    // 7. Dark Mode & System Theme verification
    await page.getByLabel("Dark theme").click();
    await expect(page.locator("html")).toHaveClass(/dark/);
    await page.screenshot({
      path: path.join(SHOTS_DIR, "site-intelligence-dark.png"),
      fullPage: true,
    });
    await page.getByLabel("System theme").click();
    await page.getByLabel("Light theme").click();

    // 8. Project MERIDIAN switch
    await page.getByLabel("Active Project").selectOption("PROJECT-MERIDIAN");
    await expect(page.getByRole("tab", { name: /Floor 1/ })).toBeVisible();
    await expect(page.getByRole("tab", { name: /Floor 2/ })).toBeVisible();
    await expect(page.getByRole("tab", { name: /Floor 3/ })).toHaveCount(0);
    await page.screenshot({
      path: path.join(SHOTS_DIR, "meridian-site-map.png"),
      fullPage: true,
    });

    // Switch back to APEX for responsive checks
    await page.getByLabel("Active Project").selectOption("PROJECT-APEX");
    await expect(page.getByRole("tab", { name: /Floor 1/ })).toBeVisible();

    // 9. Responsive checks across all 8 widths (320px to 1920px)
    for (const vp of RESPONSIVE_WIDTHS) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      await page.waitForTimeout(100);
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      );
      expect(overflow, `Horizontal overflow at ${vp.name}`).toBeLessThanOrEqual(4);
      if (vp.name === "mobile-390") {
        await page.screenshot({
          path: path.join(SHOTS_DIR, "site-intelligence-mobile.png"),
          fullPage: true,
        });
      }
    }

    expect(consoleErrors, `Console errors: ${consoleErrors.join("; ")}`).toEqual([]);
    expect(failedResponses, `Failed HTTP responses: ${failedResponses.join("; ")}`).toEqual([]);
  });
});
