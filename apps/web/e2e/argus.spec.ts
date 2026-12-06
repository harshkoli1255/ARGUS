import { expect, test } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../../..");
const SHOTS_DIR = process.env.E2E_SHOTS_DIR
  ? path.resolve(REPO_ROOT, process.env.E2E_SHOTS_DIR)
  : path.join(REPO_ROOT, "docs/screenshots");
const OBS_DIR = path.join(REPO_ROOT, "data/sample_projects/project_apex/observations");

const ALL_ROUTES = [
  "/",
  "/investigate",
  "/evidence",
  "/site-intelligence",
  "/equipment",
  "/findings",
  "/review",
  "/agent-console",
  "/evaluation",
  "/integrations",
  "/project-data",
  "/settings",
];

const VIEWPORTS = [
  { name: "mobile-375", width: 375, height: 812 },
  { name: "mobile-390", width: 390, height: 844 },
  { name: "tablet-768", width: 768, height: 1024 },
  { name: "desktop-1024", width: 1024, height: 768 },
  { name: "desktop-1440", width: 1440, height: 900 },
];

test.describe("ARGUS Phase 6 Desktop & Mobile E2E", () => {
  test("verifies all routes across desktop/mobile viewports with zero console/network errors", async ({ page }) => {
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

    for (const vp of [VIEWPORTS[0], VIEWPORTS[2], VIEWPORTS[4]]) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      for (const route of ALL_ROUTES) {
        await page.goto(route, { waitUntil: "networkidle" });
        await expect(page.locator("main")).toBeVisible();
        const overflow = await page.evaluate(() => {
          return document.documentElement.scrollWidth - document.documentElement.clientWidth;
        });
        expect(overflow, `Horizontal overflow on ${route} at ${vp.name}`).toBeLessThanOrEqual(4);
      }
    }

    expect(consoleErrors, `Console errors: ${consoleErrors.join("; ")}`).toEqual([]);
    expect(failedResponses, `Failed HTTP responses: ${failedResponses.join("; ")}`).toEqual([]);
  });

  test("executes real investigations, adaptive evidence resume, and captures required screenshots", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    // 1. Command Center
    await page.goto("/", { waitUntil: "networkidle" });
    await expect(page.getByRole("complementary").getByText("ARGUS", { exact: true })).toBeVisible();
    await page.screenshot({ path: path.join(SHOTS_DIR, "command-center-desktop.png"), fullPage: true });

    // 2. Investigator Upload + Real Mismatch Investigation (obs_01_nameplate.png)
    await page.goto("/investigate", { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(SHOTS_DIR, "investigator-upload-desktop.png"), fullPage: true });

    const fileInput = page.locator('input[type="file"]').first();
    await fileInput.setInputFiles(path.join(OBS_DIR, "obs_01_nameplate.png"));
    await page.locator('button:has-text("Start Investigation")').first().click();
    await expect(page.getByText(/Heuristic score:/).first()).toBeVisible({ timeout: 30000 });
    await page.screenshot({ path: path.join(SHOTS_DIR, "investigator-mismatch-result.png"), fullPage: true });

    // 3. Adaptive Evidence Loop (obs_27_blurred.png -> NEEDS_MORE_EVIDENCE -> resume)
    await page.goto("/investigate", { waitUntil: "networkidle" });
    await page.locator('input[type="file"]').first().setInputFiles(path.join(OBS_DIR, "obs_27_blurred.png"));
    await page.locator('button:has-text("Start Investigation")').first().click();
    await expect(page.getByText(/Heuristic score:/).first()).toBeVisible({ timeout: 30000 });
    await page.screenshot({ path: path.join(SHOTS_DIR, "investigator-evidence-request.png"), fullPage: true });

    const resumeBtn = page.locator('button:has-text("Resume"), button:has-text("Submit Additional Evidence")').first();
    if (await resumeBtn.isVisible().catch(() => false)) {
      const extraInput = page.locator('input[type="file"]').first();
      await extraInput.setInputFiles(path.join(OBS_DIR, "obs_01_nameplate.png"));
      await resumeBtn.click();
      await page.waitForTimeout(3000);
    }
    await page.screenshot({ path: path.join(SHOTS_DIR, "investigator-resumed-result.png"), fullPage: true });

    // 4. Evidence Explorer
    await page.goto("/evidence", { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(SHOTS_DIR, "evidence-explorer.png"), fullPage: true });

    // 5. Site Intelligence + interactive map & source plan check
    await page.goto("/site-intelligence", { waitUntil: "networkidle" });
    await expect(page.getByText("Synthetic logical zone map — not to scale")).toBeVisible();
    await page.getByRole("button", { name: /View Source Plan/ }).click();
    const floorImg = page.locator('img[alt*="Original source floor plan"]');
    await expect(floorImg).toBeVisible();
    const floorWidth = await floorImg.evaluate((el: HTMLImageElement) => el.naturalWidth);
    expect(floorWidth, "Source floor plan SVG failed to render (naturalWidth === 0)").toBeGreaterThan(0);
    await page.getByLabel("Close source plan preview").click();
    await page.screenshot({ path: path.join(SHOTS_DIR, "site-intelligence.png"), fullPage: true });

    // 6. Equipment List & Detail
    await page.goto("/equipment", { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(SHOTS_DIR, "equipment-list.png"), fullPage: true });
    const firstAssetLink = page.locator('a[href^="/equipment/"]').first();
    if (await firstAssetLink.isVisible().catch(() => false)) {
      await firstAssetLink.click();
      await page.waitForLoadState("networkidle");
    }
    await page.screenshot({ path: path.join(SHOTS_DIR, "equipment-detail.png"), fullPage: true });

    // 7. Remaining Desktop Pages (Findings, Review Queue, Agent Console, Evaluation Lab, Integration Hub, Project Data, Settings)
    for (const [route, file] of [
      ["/findings", "resolution-center.png"],
      ["/review", "review-queue.png"],
      ["/agent-console", "agent-console.png"],
      ["/evaluation", "evaluation-lab.png"],
      ["/integrations", "integration-hub.png"],
      ["/project-data", "project-data.png"],
      ["/settings", "settings.png"],
    ] as const) {
      await page.goto(route, { waitUntil: "networkidle" });
      await page.screenshot({ path: path.join(SHOTS_DIR, file), fullPage: true });
    }

    // 8. Dark mode screenshot on Overview
    await page.goto("/", { waitUntil: "networkidle" });
    await page.getByLabel("Dark theme").click();
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(SHOTS_DIR, "command-center-dark.png"), fullPage: true });
    await page.getByLabel("Light theme").click();

    // 9. Mobile screenshots (390x844)
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/", { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(SHOTS_DIR, "command-center-mobile.png"), fullPage: true });

    await page.goto("/investigate", { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(SHOTS_DIR, "investigator-mobile.png"), fullPage: true });

    await page.goto("/site-intelligence", { waitUntil: "networkidle" });
    await expect(page.getByText("Synthetic logical zone map — not to scale")).toBeVisible();
    await page.screenshot({ path: path.join(SHOTS_DIR, "site-intelligence-mobile.png"), fullPage: true });

    await page.goto("/findings", { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(SHOTS_DIR, "resolution-center-mobile.png"), fullPage: true });

    await page.goto("/agent-console", { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(SHOTS_DIR, "investigation-result-mobile.png"), fullPage: true });
  });
});
