import { test, expect, request } from "@playwright/test";
import { signIn } from "./support/auth";

test.use({ baseURL: "http://localhost:3000" });

const BASE_URL = "http://localhost:3000";

test.describe("AQVERA Academic Tools (E2E)", () => {
  test("catalog filters, standalone execution, and chat-linked execution", async ({
    page,
  }) => {
    test.setTimeout(180_000);
    await signIn(page);

    // Standalone workbench: filter to chemistry and search for molar mass.
    await page.goto("/tools");
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("heading", { name: "Academic Tools" })
    ).toBeVisible();

    await page.locator("#tool-domain").selectOption("chemistry");
    await page.locator("#tool-level").selectOption("core");
    await expect(page.getByText(/\d+ of 240 tools/)).toBeVisible();

    await page.locator("#tool-search").fill("molar mass");
    await page.getByRole("button", { name: /Molar Mass/ }).click();
    await expect(
      page.getByRole("heading", { name: /Molar Mass & Composition/ })
    ).toBeVisible();

    await page.getByRole("button", { name: "Run tool" }).click();
    await expect(page.getByText("Standalone result")).toBeVisible();
    await expect(page.getByText(/g\/mol/).first()).toBeVisible();

    // Create a conversation through the real API, then open the chat page.
    const token = await page.evaluate(() =>
      localStorage.getItem("aqvera_access_token")
    );
    expect(token).toBeTruthy();
    const api = await request.newContext({
      baseURL: BASE_URL,
      extraHTTPHeaders: { Authorization: `Bearer ${token}` },
    });
    let conversationId: number;
    try {
      const res = await api.post("/api/conversations", {
        data: { title: `Tool UI check ${Date.now().toString(36)}` },
      });
      expect(res.ok()).toBeTruthy();
      conversationId = ((await res.json()) as { id: number }).id;
    } finally {
      await api.dispose();
    }

    await page.goto(`/chat/${conversationId}`);
    await page.waitForLoadState("networkidle");
    await page.getByRole("button", { name: "Open academic tools" }).click();

    const dialog = page.getByRole("dialog", { name: "Academic tools" });
    await expect(dialog).toBeVisible();
    await dialog.locator("#tool-search").fill("GCD");
    await dialog.getByRole("button", { name: /GCD & LCM/ }).click();
    await dialog.getByRole("button", { name: "Run tool" }).click();
    await expect(dialog.getByText("Saved to conversation")).toBeVisible();
    await expect(dialog.getByText("GCD = 12, LCM = 360.")).toBeVisible();

    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    await expect(
      page.getByText("Saved tool results in this conversation (1)")
    ).toBeVisible();
  });
});
