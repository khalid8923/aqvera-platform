import { test, expect } from "@playwright/test";
import { signIn } from "./support/auth";

test("Course CRUD workflow", async ({ page }) => {
  await signIn(page);
  const stamp = Date.now();
  const originalTitle = `E2E Mathematics ${stamp}`;
  const updatedTitle = `E2E Advanced Mathematics ${stamp}`;

  await page.goto("/courses");
  await page.waitForLoadState("networkidle");
  await expect(
    page.locator("main").getByRole("heading", { name: "Course Library" })
  ).toBeVisible();

  await page.getByRole("button", { name: "Create course" }).first().click();
  const createDialog = page.getByRole("dialog");
  await expect(createDialog.getByRole("heading", { name: "Create course" })).toBeVisible();
  await createDialog.getByLabel("Course title").fill(originalTitle);
  await createDialog.getByLabel("Course code").fill(`E2E${stamp}`);
  await createDialog.getByLabel("Semester").fill("Fall 2026");
  await createDialog.getByLabel("Academic section").selectOption("mathematics");
  await createDialog.getByRole("button", { name: "Create course" }).click();

  await expect(page.getByRole("link", { name: originalTitle })).toBeVisible();

  await page.getByRole("link", { name: originalTitle }).click();
  await expect(
    page.locator("main").getByRole("heading", { name: originalTitle })
  ).toBeVisible();
  await expect(page).toHaveURL(/\/courses\/\d+/);

  await page.goto("/courses");
  await page.waitForLoadState("networkidle");
  const row = page
    .locator("li")
    .filter({ has: page.getByRole("link", { name: originalTitle }) });
  await row.getByRole("button", { name: `Edit ${originalTitle}` }).click();

  const editDialog = page.getByRole("dialog");
  await expect(editDialog.getByRole("heading", { name: "Edit course" })).toBeVisible();
  await editDialog.getByLabel("Course title").fill(updatedTitle);
  await editDialog.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("link", { name: updatedTitle })).toBeVisible();

  const updatedRow = page
    .locator("li")
    .filter({ has: page.getByRole("link", { name: updatedTitle }) });
  await updatedRow.getByRole("button", { name: "Archive" }).click();
  await expect(page.getByRole("link", { name: updatedTitle })).not.toBeVisible();

  await page.getByRole("button", { name: "Show archived" }).click();
  const archivedRow = page
    .locator("li")
    .filter({ has: page.getByRole("link", { name: updatedTitle }) });
  await expect(archivedRow.getByText("Archived")).toBeVisible();

  await archivedRow.getByRole("button", { name: `Delete ${updatedTitle}` }).click();
  const deleteDialog = page.getByRole("dialog");
  await expect(deleteDialog.getByRole("heading", { name: "Delete course" })).toBeVisible();
  await deleteDialog.getByRole("button", { name: "Delete course" }).click();
  await expect(page.getByRole("link", { name: updatedTitle })).not.toBeVisible();
});
