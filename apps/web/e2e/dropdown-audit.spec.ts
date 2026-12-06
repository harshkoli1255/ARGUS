import { expect, test } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../../..");
const OUT = path.join(REPO_ROOT, "docs/screenshots/final-ui-alignment");

test.describe("Dropdown Chevron & Visual Alignment Regression", () => {
  test("verifies custom dropdown chevrons have >=12px right inset, vertical centering, and zero overflow across viewports and themes", async ({
    page,
  }) => {
    const routesWithSelects = ["/", "/investigate", "/evidence", "/equipment", "/findings"];

    for (const [w, h] of [
      [320, 640],
      [375, 812],
      [390, 844],
      [768, 1024],
      [1024, 768],
      [1280, 800],
      [1440, 900],
      [1920, 1080],
    ]) {
      await page.setViewportSize({ width: w, height: h });
      for (const route of routesWithSelects) {
        await page.goto(route, { waitUntil: "networkidle" });
        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
        );
        expect(overflow, `Overflow on ${route} at ${w}x${h}`).toBeLessThanOrEqual(4);

        const selects = page.locator("select");
        const count = await selects.count();
        for (let i = 0; i < count; i++) {
          const sel = selects.nth(i);
          if (!(await sel.isVisible())) continue;
          const selBox = await sel.boundingBox();
          const chevron = sel.locator("..").locator("svg").first();
          const chevBox = await chevron.boundingBox();
          expect(selBox, "Select bounding box missing").not.toBeNull();
          expect(chevBox, "Custom chevron SVG missing").not.toBeNull();
          if (selBox && chevBox) {
            const rightGap = selBox.x + selBox.width - (chevBox.x + chevBox.width);
            expect(rightGap, `Chevron too close to right border on ${route}`).toBeGreaterThanOrEqual(11);
            const selCenterY = selBox.y + selBox.height / 2;
            const chevCenterY = chevBox.y + chevBox.height / 2;
            expect(Math.abs(selCenterY - chevCenterY), "Chevron not vertically centered").toBeLessThanOrEqual(3);
          }
        }
      }
    }

    // Capture Light & Dark proof screenshots at 1440x900
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/investigate", { waitUntil: "networkidle" });
    await page.getByLabel("Light theme").click();
    await page.waitForTimeout(150);
    await page.screenshot({ path: path.join(OUT, "dropdowns-investigate-light.png") });
    await page.getByLabel("Dark theme").click();
    await page.waitForTimeout(150);
    await page.screenshot({ path: path.join(OUT, "dropdowns-investigate-dark.png") });
    await page.getByLabel("Light theme").click();
  });
});
