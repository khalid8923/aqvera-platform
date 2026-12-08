import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { getAuditCourse, signIn } from "./support/auth";

test.describe("AQVERA Accessibility Audit (axe-core)", () => {
  test("no critical/serious violations across the core pages", async ({ page }) => {
    test.setTimeout(300_000);
    const course = await getAuditCourse();
    await signIn(page);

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

    for (const { path, label } of pages) {
      await page.goto(path);
      await page.waitForLoadState("load");
      await page.waitForTimeout(500);

      const results = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
        .analyze();

      const violations = results.violations.filter(
        (violation) => violation.impact === "critical" || violation.impact === "serious"
      );

      expect(
        violations.map((violation) => ({
          page: label,
          id: violation.id,
          help: violation.help,
          targets: violation.nodes.map((node) => node.target),
        }))
      ).toEqual([]);
    }
  });
});
