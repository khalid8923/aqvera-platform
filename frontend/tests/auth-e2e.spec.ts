import { test, expect, request } from "@playwright/test";
import type { Page } from "@playwright/test";

const BASE = "http://localhost:3000";

test.use({ baseURL: BASE });

function uniqueEmail(prefix: string) {
  return `${prefix}-${Date.now()}-${Math.floor(Math.random() * 10000)}@example.com`;
}

async function waitForAuthResponse(page: Page, path: string) {
  return page.waitForResponse((r) => r.url().includes(path));
}

test.describe("Auth end-to-end via real forms", () => {
  test("register new user via form, then login via form, then access protected dashboard", async ({
    page,
  }) => {
    const email = uniqueEmail("kb-e2e-reg");
    const password = "SecurePass123!";

    // ---- REGISTER via form ----
    await page.goto("/register");
    await page.waitForLoadState("networkidle");

    const regResponsePromise = waitForAuthResponse(page, "/api/auth/register");
    await page.locator("#register-name").fill("E2E Reg User");
    await page.locator("#register-email").fill(email);
    await page.locator("#register-password").fill(password);
    await page.locator("#register-confirm-password").fill(password);
    await page.locator("button[type=submit]").click();

    const regResponse = await regResponsePromise;
    await expect(regResponse.ok()).toBeTruthy();
    console.log("REGISTER status:", regResponse.status());

    // After register, login auto-fires, then redirect to /onboarding
    const loginAfterReg = await waitForAuthResponse(page, "/api/auth/login");
    await expect(loginAfterReg.ok()).toBeTruthy();
    console.log("LOGIN-AFTER-REGISTER status:", loginAfterReg.status());

    await page.waitForURL(/.*\/onboarding/, { timeout: 15000 });
    console.log("POST-REGISTER URL:", page.url());
    expect(page.url()).toContain("/onboarding");

    // Clear tokens to simulate logout
    await page.evaluate(() => {
      localStorage.removeItem("aqvera_access_token");
      localStorage.removeItem("aqvera_refresh_token");
    });

    // ---- LOGIN via form ----
    await page.goto("/login");
    await page.waitForLoadState("networkidle");
    const loginResponsePromise = waitForAuthResponse(page, "/api/auth/login");
    await page.locator("#login-email").fill(email);
    await page.locator("#login-password").fill(password);
    await page.locator("button[type=submit]").click();

    const loginResponse = await loginResponsePromise;
    await expect(loginResponse.ok()).toBeTruthy();
    const body = await loginResponse.json();
    console.log("LOGIN response keys:", Object.keys(body));
    expect(body.access_token).toBeTruthy();
    expect(body.refresh_token).toBeTruthy();

    await page.waitForURL(/.*\/dashboard/, { timeout: 15000 });
    console.log("POST-LOGIN URL:", page.url());
    expect(page.url()).toContain("/dashboard");

    // ---- Protected dashboard loads ----
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("heading", { name: /Welcome back/ })
    ).toBeVisible();
  });

  test("login rejects wrong password with clear error", async ({ page }) => {
    const api = await request.newContext({ baseURL: BASE });
    const email = uniqueEmail("kb-e2e-wrong");
    await api.post("/api/auth/register", {
      data: { email, password: "SecurePass123!", full_name: "Wrong Pass User" },
    });
    await api.dispose();

    await page.goto("/login");
    await page.waitForLoadState("networkidle");
    const responsePromise = waitForAuthResponse(page, "/api/auth/login");
    await page.locator("#login-email").fill(email);
    await page.locator("#login-password").fill("WrongPassword123!");
    await page.locator("button[type=submit]").click();

    const response = await responsePromise;
    await expect(response.ok()).toBeFalsy();
    await expect(
      page.locator('[role="alert"]').filter({ hasText: /Incorrect email/ })
    ).toBeVisible();
  });
});
