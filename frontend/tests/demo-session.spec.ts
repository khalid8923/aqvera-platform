import { test, expect, BrowserContext } from "@playwright/test";

test.use({ baseURL: "http://localhost:3000" });

async function waitForDemoCookie(context: BrowserContext) {
  for (let i = 0; i < 30; i++) {
    const cookies = await context.cookies();
    if (cookies.some((c) => c.name === "aqvera_demo_session")) return;
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error("demo session cookie never appeared");
}

test.describe("Login-free demo session", () => {
  test("fresh visitor lands on /discover with a demo session and no login prompt", async ({
    page,
    context,
  }) => {
    await context.clearCookies();
    await page.goto("/");
    await page.waitForLoadState("load");
    await expect(page).toHaveURL(/.*\/discover/);

    await waitForDemoCookie(context);
    const cookies = await context.cookies();
    const demoCookie = cookies.find((c) => c.name === "aqvera_demo_session");
    expect(demoCookie).toBeTruthy();
    expect(demoCookie!.httpOnly).toBeTruthy();
    expect(demoCookie!.path).toBe("/");

    await expect(page.locator("main")).toBeVisible();
    await expect(
      page.getByRole("button", { name: /sign in|log in|create account/i }),
    ).toHaveCount(0);
  });

  test("session persists after refresh", async ({ page, context }) => {
    await context.clearCookies();
    await page.goto("/discover");
    await page.waitForLoadState("load");
    await waitForDemoCookie(context);
    const before = await context.cookies();
    const demoBefore = before.find((c) => c.name === "aqvera_demo_session");
    expect(demoBefore).toBeTruthy();

    await page.reload();
    await page.waitForLoadState("load");
    await waitForDemoCookie(context);
    await expect(page).toHaveURL(/.*\/discover/);

    const after = await context.cookies();
    const demoAfter = after.find((c) => c.name === "aqvera_demo_session");
    expect(demoAfter).toBeTruthy();
    expect(demoAfter!.value).toBe(demoBefore!.value);
  });

  test("/login and /register redirect to /discover in demo mode", async ({
    page,
  }) => {
    for (const path of ["/login", "/register"]) {
      await page.goto(path);
      await page.waitForLoadState("load");
      await expect(page).toHaveURL(/.*\/discover/);
    }
  });
});
