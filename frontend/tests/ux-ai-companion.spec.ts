import { test } from "@playwright/test";
import { signIn } from "./support/auth";

const AUDIT_DIR = "D:/AQVERA/artifacts/ux-audit";

const BREAKPOINTS = [
  { name: "mobile", width: 390, height: 844 },
  { name: "tablet", width: 768, height: 1024 },
  { name: "desktop", width: 1440, height: 900 },
];

test.describe("AQVERA AI Companion", () => {
  test("launcher + open state at each breakpoint", async ({ page }) => {
    test.setTimeout(180_000);
    await signIn(page);

    for (const { name, width, height } of BREAKPOINTS) {
      await page.setViewportSize({ width, height });
      await page.goto("/dashboard");
      await page.waitForLoadState("networkidle");
      await page.waitForTimeout(300);

      // Closed state: launcher button visible
      await page.screenshot({
        path: `${AUDIT_DIR}/ai-companion-closed-${name}.png`,
        fullPage: true,
      });

      const launcher = page.getByRole("button", { name: "Open AI study companion" });
      const launcherVisible = await launcher.isVisible();

      if (launcherVisible) {
        await launcher.click();
        // Wait briefly for any open animation/state change
        await page.waitForTimeout(700);
      }

      // After click state (open if wired, else still closed)
      await page.screenshot({
        path: `${AUDIT_DIR}/ai-companion-after-click-${name}.png`,
        fullPage: true,
      });

      // Record whether the panel heading ever appears
      const panelOpened = await page
        .getByRole("heading", { name: "AI study companion" })
        .isVisible()
        .catch(() => false);
      // eslint-disable-next-line no-console
      console.log(`AI_COMPANION_${name.toUpperCase()}: launcherVisible=${launcherVisible} panelOpened=${panelOpened}`);
    }
  });
});
