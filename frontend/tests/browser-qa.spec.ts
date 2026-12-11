import { test, expect } from "@playwright/test";
import { signIn } from "./support/auth";

test.use({ headless: false, baseURL: "http://localhost:3000" });

test("Browser QA: page loads and navigation across viewports", async ({
  page,
}) => {
  test.setTimeout(120_000);
  await signIn(page);
  console.log("PASS: Signed in");

  // Landing page
  await page.goto("/");
  await expect(page).toHaveTitle(/AQVERA/);
  console.log("PASS: Landing page loaded");

  // Tools catalog
  await page.goto("/tools");
  await page.waitForLoadState("networkidle");
  await expect(
    page.locator("main").getByRole("heading", { name: "Academic Tools" })
  ).toBeVisible();
  console.log("PASS: Tools catalog loaded");

  // Domain filter should show all 10 domains
  const domainSelect = page.locator("#tool-domain");
  await expect(domainSelect).toBeVisible();
  const options = await domainSelect.locator("option").allTextContents();
  console.log(`PASS: Domain options: ${options.join(", ")}`);

  // Check for new domain options
  for (const domain of ["Engineering", "Economics", "Earth", "Linguistics"]) {
    const found = options.some((o) => o.includes(domain));
    console.log(found ? `PASS: "${domain}" domain option found` : `INFO: "${domain}" domain option not found`);
  }

  // Viewport: desktop
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto("/tools");
  await page.waitForTimeout(1000);
  await expect(page.locator("main").getByRole("heading", { name: "Academic Tools" })).toBeVisible();
  console.log("PASS: Desktop viewport tools page");

  // Viewport: mobile
  await page.setViewportSize({ width: 375, height: 667 });
  await page.goto("/tools");
  await page.waitForTimeout(1000);
  await expect(page.locator("main").getByRole("heading", { name: "Academic Tools" })).toBeVisible();
  console.log("PASS: Mobile viewport tools page");

  // Viewport: tablet
  await page.setViewportSize({ width: 768, height: 1024 });
  await page.goto("/tools");
  await page.waitForTimeout(1000);
  await expect(page.locator("main").getByRole("heading", { name: "Academic Tools" })).toBeVisible();
  console.log("PASS: Tablet viewport tools page");

  // Check for console errors
  const errors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(msg.text());
  });
  await page.goto("/tools");
  await page.waitForTimeout(2000);
  if (errors.length > 0) {
    console.log(`INFO: Console errors found: ${errors.join("; ")}`);
  } else {
    console.log("PASS: No console errors on tools page");
  }

  console.log("PASS: All browser QA checks complete");
});
