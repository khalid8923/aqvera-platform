import { test, expect } from "@playwright/test";
import { getAuditCourse, signIn } from "./support/auth";

test.use({ baseURL: "http://localhost:3000" });

test.describe("Academic Sections", () => {
  test("sections explorer lists all five sections", async ({ page }) => {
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

  test("clicking a section opens the section page", async ({ page }) => {
    await page.goto("/sections");
    await page.waitForLoadState("networkidle");

    await page
      .locator("main")
      .getByRole("link", { name: "Mathematics & Statistics" })
      .click();
    await expect(page).toHaveURL(/.*\/sections\/mathematics/);
    await expect(
      page.locator("main").getByRole("heading", { name: "Mathematics & Statistics", exact: true })
    ).toBeVisible();
    await expect(
      page.locator("main").getByRole("heading", { name: "Calculus", exact: true })
    ).toBeVisible();
  });
});

test.describe("Course Workspace", () => {
  test("course workspace renders for an owned course", async ({ page }) => {
    const course = await getAuditCourse();
    await signIn(page);
    await page.goto(`/courses/${course.id}`);
    await page.waitForLoadState("networkidle");

    await expect(
      page.locator("main").getByRole("heading", { name: course.title })
    ).toBeVisible();
    await expect(page.getByText("This page couldn't load")).not.toBeVisible();
  });
});

test.describe("AI Chat", () => {
  test("chat draft loads with the learning companion welcome", async ({ page }) => {
    await signIn(page);
    await page.goto("/chat/general-calculus");
    await page.waitForLoadState("networkidle");

    await expect(page.getByText(/AQVERA AI learning companion/)).toBeVisible();
  });

  test("sending a message saves it and reports provider status honestly", async ({ page }) => {
    await signIn(page);
    await page.goto("/chat/general-calculus");
    await page.waitForLoadState("networkidle");

    await page.getByPlaceholder(/Ask anything about your courses/).fill("hello");
    await page.getByRole("button", { name: "Send", exact: true }).click();

    await expect(page.getByRole("log", { name: "Conversation messages" }).getByText("hello")).toBeVisible();
    await expect(page.getByText(/Your message was saved to this conversation/)).toBeVisible();
    await expect(page.getByText(/No live AI provider is configured/).first()).toBeVisible();
    await expect(page).toHaveURL(/\/chat\/\d+/);
  });
});
