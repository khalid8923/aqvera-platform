import { test } from "@playwright/test";
import { getAuditCourse, signIn } from "./support/auth";

const AUDIT_DIR = "D:/AQVERA/artifacts/ux-audit";

const BREAKPOINTS = [
  { name: "mobile", width: 390, height: 844 },
  { name: "tablet", width: 768, height: 1024 },
  { name: "desktop", width: 1440, height: 900 },
];

test.describe("AQVERA UX Screenshot Audit", () => {
  test("captures dashboard, courses, course workspace, and AI companion at 3 breakpoints", async ({
    page,
  }) => {
    test.setTimeout(300_000);
    const course = await getAuditCourse();
    await signIn(page);

    const pages = [
      { path: "/dashboard", label: "dashboard" },
      { path: "/courses", label: "courses" },
      { path: `/courses/${course.id}`, label: "course-workspace" },
    ];

    for (const { path, label } of pages) {
      for (const { name, width, height } of BREAKPOINTS) {
        await page.setViewportSize({ width, height });
        await page.goto(path);
        await page.waitForLoadState("load");
        await page.waitForTimeout(500);
        await page.screenshot({
          path: `${AUDIT_DIR}/${label}-${name}.png`,
          fullPage: true,
        });
      }
    }

    // AI Companion: open via floating AiLauncher, then capture at each breakpoint
    for (const { name, width, height } of BREAKPOINTS) {
      await page.setViewportSize({ width, height });
      await page.goto("/dashboard");
      await page.waitForLoadState("load");
      await page.waitForTimeout(500);

      const launcher = page.getByRole("button", { name: "Open AI study companion" });
      if (await launcher.isVisible()) {
        await launcher.click();
        await page
          .getByText("AI study companion", { exact: true })
          .last()
          .waitFor();
        await page.waitForTimeout(350);
      }

      await page.screenshot({
        path: `${AUDIT_DIR}/ai-companion-${name}.png`,
        fullPage: true,
      });
    }
  });
});
