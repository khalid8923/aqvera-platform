import { test } from "@playwright/test";
import { getAuditCourse, signIn } from "./support/auth";

const AUDIT_DIR = "D:/AQVERA/artifacts/ux-audit";

test.describe("AQVERA Visual Audit", () => {
  test("captures every page at mobile, tablet, and desktop", async ({ page }) => {
    test.setTimeout(300_000);
    const course = await getAuditCourse();

    const pages = [
      { path: "/", label: "landing" },
      { path: "/login", label: "login" },
      { path: "/register", label: "register" },
      { path: "/dashboard", label: "dashboard" },
      { path: "/courses", label: "course-library" },
      { path: `/courses/${course.id}`, label: "course-workspace" },
      { path: "/sections", label: "sections-explorer" },
      { path: "/sections/mathematics", label: "section-page" },
      { path: "/chat/general-calculus", label: "chat" },
      { path: "/learning", label: "study-overview" },
      { path: "/notes", label: "notes" },
      { path: "/flashcards", label: "flashcards" },
      { path: "/assessments", label: "assessments" },
      { path: "/tools", label: "academic-tools" },
      { path: "/progress", label: "progress" },
      { path: "/resources", label: "resources" },
      { path: "/settings", label: "settings" },
      { path: "/onboarding", label: "onboarding" },
    ];

    const breakpoints = [
      { name: "mobile", width: 390, height: 844 },
      { name: "tablet", width: 768, height: 1024 },
      { name: "desktop", width: 1440, height: 900 },
    ];

    await signIn(page);

    for (const { path, label } of pages) {
      for (const { name, width, height } of breakpoints) {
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
  });
});
