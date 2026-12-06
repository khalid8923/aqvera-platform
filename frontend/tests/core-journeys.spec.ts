import { test, expect } from "@playwright/test";
import { getAuditCourse, signIn } from "./support/auth";

test.use({ baseURL: "http://localhost:3000" });

test.describe("AQVERA Core Journeys (E2E)", () => {
  test("landing page renders with primary CTA", async ({ page }) => {
    await page.goto("/");
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("link", { name: /Start your first course/ })
    ).toBeVisible();
    await expect(page.locator("main").locator("h1")).toBeVisible();
  });

  test("dashboard loads for a signed-in learner", async ({ page }) => {
    await signIn(page);
    await page.goto("/dashboard");
    await page.waitForLoadState("networkidle");
    await expect(page.locator("main").getByRole("heading", { name: /Welcome back/ })).toBeVisible();
  });

  test("course library renders", async ({ page }) => {
    await signIn(page);
    await page.goto("/courses");
    await page.waitForLoadState("networkidle");
    await expect(page.locator("main").getByRole("heading", { name: "Course Library" })).toBeVisible();
  });

  test("academic sections explorer lists all five sections", async ({ page }) => {
    await page.goto("/sections");
    await page.waitForLoadState("networkidle");
    const main = page.locator("main");
    for (const section of [
      "Mathematics & Statistics",
      "Programming & Computer Science",
      "Languages",
      "Natural Sciences",
      "Humanities & Social Sciences",
    ]) {
      await expect(main.getByRole("heading", { name: section, exact: true })).toBeVisible();
    }
  });

  test("course workspace loads for an owned course id", async ({ page }) => {
    const course = await getAuditCourse();
    await signIn(page);
    await page.goto(`/courses/${course.id}`);
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("heading", { name: course.title })
    ).toBeVisible();
    await expect(page.getByText("This page couldn't load")).not.toBeVisible();
  });

  test("settings page renders account settings", async ({ page }) => {
    await signIn(page);
    await page.goto("/settings");
    await page.waitForLoadState("networkidle");
    await expect(page.locator("main").getByRole("heading", { name: "Settings" })).toBeVisible();
  });

  test("learning page renders the study overview", async ({ page }) => {
    await signIn(page);
    await page.goto("/learning");
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("heading", { name: "Study overview" })
    ).toBeVisible();
    await expect(page.getByText("Coming in Phase 2")).not.toBeVisible();
  });

  test("resources page renders", async ({ page }) => {
    await signIn(page);
    await page.goto("/resources");
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("heading", { name: "Study resources" })
    ).toBeVisible();
  });

  test("chat draft page loads", async ({ page }) => {
    await signIn(page);
    await page.goto("/chat/general-calculus");
    await page.waitForLoadState("networkidle");
    await expect(page.getByPlaceholder(/Ask anything about your courses/)).toBeVisible();
  });

  test("navigation is available on dashboard at every breakpoint", async ({ page }) => {
    await signIn(page);
    await page.goto("/dashboard");
    await page.waitForLoadState("networkidle");

    const openNavigation = page.getByRole("button", { name: "Open navigation" });
    if (await openNavigation.isVisible()) {
      await openNavigation.click();
    }

    await expect(page.getByRole("link", { name: "Dashboard" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Course Library" })).toBeVisible();
  });
});
