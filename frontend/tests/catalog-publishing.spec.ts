import { test, expect, request } from "@playwright/test";
import { signInAs } from "./support/auth";

const BASE_URL = "http://localhost:3000";

async function apiCall(method: string, path: string, body?: unknown, token?: string) {
  const api = await request.newContext({ baseURL: BASE_URL });
  try {
    const headers: Record<string, string> = {};
    if (token) headers.Authorization = `Bearer ${token}`;
    const options = body ? { data: body, headers } : { headers };
    const normalized = method.toUpperCase();
    const res =
      normalized === "GET"
        ? await api.get(path, options)
        : normalized === "POST"
          ? await api.post(path, options)
          : normalized === "PUT"
            ? await api.put(path, options)
            : normalized === "PATCH"
              ? await api.patch(path, options)
              : normalized === "DELETE"
                ? await api.delete(path, options)
                : (() => {
                    throw new Error(`Unsupported method: ${method}`);
                  })();
    const json = await res.json().catch(() => null);
    return { ok: res.ok(), status: res.status(), json };
  } finally {
    await api.dispose();
  }
}

async function getToken(email: string, password: string): Promise<string> {
  const api = await request.newContext({ baseURL: BASE_URL });
  try {
    await api.post("/api/auth/register", {
      data: { email, password, full_name: "E2E User" },
    });
    const res = await api.post("/api/auth/login", { data: { email, password } });
    if (!res.ok()) throw new Error(`login failed for ${email}: ${res.status()}`);
    return (await res.json()).access_token as string;
  } finally {
    await api.dispose();
  }
}

test.describe("Public course catalog and two-user authorization", () => {
  test("Student A publishes a course with real lesson content; Student B discovers, enrolls, completes, and sees progress", async ({
    page,
    context,
  }) => {
    const stamp = Date.now();
    const emailA = `studentA${stamp}@example.com`;
    const emailB = `studentB${stamp}@example.com`;
    const password = "secret123";

    // ---- Student A: author and publish ----
    await signInAs(page, emailA, password);
    await page.goto("/courses");
    await page.waitForLoadState("networkidle");

    await page.getByRole("button", { name: "Create course" }).first().click();
    const createDialog = page.getByRole("dialog");
    await expect(createDialog.getByRole("heading", { name: "Create course" })).toBeVisible();
    await createDialog.getByLabel("Course title").fill(`Introduction to Biology ${stamp}`);
    await createDialog.getByLabel("Course code").fill(`BIO${stamp}`);
    await createDialog.getByLabel("Semester").fill("Fall 2026");
    await createDialog.getByLabel("Academic section").selectOption("natural_sciences");
    await createDialog.getByRole("button", { name: "Create course" }).click();
    await expect(
      page.getByRole("link", { name: `Introduction to Biology ${stamp}` })
    ).toBeVisible();

    const courseLink = page.getByRole("link", { name: `Introduction to Biology ${stamp}` });
    await courseLink.click();
    await expect(
      page.locator("main").getByRole("heading", { name: `Introduction to Biology ${stamp}` })
    ).toBeVisible();

    // Organize: add a topic.
    await page.getByRole("button", { name: "Add topic" }).click();
    const topicDialog = page.getByRole("dialog");
    await expect(topicDialog.getByRole("heading", { name: "Add topic" })).toBeVisible();
    await topicDialog.getByLabel("Topic title").fill("Chapter 1: Cells");
    await topicDialog.getByRole("button", { name: "Add topic" }).click();
    await expect(page.getByText("Chapter 1: Cells")).toBeVisible();

    // Create and edit actual lesson content.
    await page.getByRole("button", { name: "Add lesson" }).click();
    const lessonDialog = page.getByRole("dialog");
    await expect(lessonDialog.getByRole("heading", { name: "Add lesson" })).toBeVisible();
    await lessonDialog.getByLabel("Lesson title").fill("What is a cell?");
    await lessonDialog
      .getByLabel("Lesson content")
      .fill("# The cell\n\nThe cell is the basic structural and functional unit of life.\n\n> All living things are made of cells.");
    await lessonDialog.getByRole("button", { name: "Add lesson" }).click();
    await expect(
      page.getByRole("link", { name: "What is a cell?" })
    ).toBeVisible();

    // Publish the course.
    await page.getByRole("button", { name: "Publish" }).click();
    await expect(page.getByRole("button", { name: "Unpublish" })).toBeVisible();
    await page.waitForLoadState("networkidle");

    const courseId = await page.evaluate(() => {
      const match = window.location.pathname.match(/\/courses\/(\d+)/);
      return match ? Number(match[1]) : null;
    });
    expect(courseId).toBeGreaterThan(0);

    // ---- Student B: discover, enroll, study ----
    const pageB = await context.newPage();
    await signInAs(pageB, emailB, password);
    await pageB.goto("/catalog");
    await pageB.waitForLoadState("networkidle");

    await expect(
      pageB.getByRole("link", { name: `Introduction to Biology ${stamp}` })
    ).toBeVisible();

    await pageB.getByRole("link", { name: `Introduction to Biology ${stamp}` }).click();
    await expect(
      pageB.locator("main").getByRole("heading", { name: `Introduction to Biology ${stamp}` })
    ).toBeVisible();

    // Enroll (re-loads the syllabus with lessons now that enrolled).
    await pageB.getByRole("button", { name: "Start learning" }).click();
    await expect(
      pageB.getByRole("link", { name: "What is a cell?" })
    ).toBeVisible();

    // Open the lesson.
    await pageB.getByRole("link", { name: "What is a cell?" }).click();
    await expect(pageB.getByRole("heading", { name: "What is a cell?" }).first()).toBeVisible();
    await expect(pageB.getByText("The cell is the basic structural and functional unit of life.")).toBeVisible();

    // Complete the lesson.
    await pageB.getByRole("button", { name: "Mark complete" }).click();
    await expect(pageB.getByRole("button", { name: "Marked complete" })).toBeVisible();

    // Persistent progress: reload and confirm completion persists.
    await pageB.reload();
    await pageB.waitForLoadState("networkidle");
    await expect(pageB.getByRole("button", { name: "Marked complete" })).toBeVisible();
  });

  test("Student B cannot access an unpublished course or edit Student A's course", async ({
    page,
  }) => {
    const stamp = Date.now();
    const emailA = `authA${stamp}@example.com`;
    const emailB = `authB${stamp}@example.com`;
    const password = "secret123";

    // Student A creates an unpublished course and a published course.
    const tokenA = await getToken(emailA, password);
    const draft = await apiCall(
      "post",
      "/api/courses",
      {
        title: `Secret Draft ${stamp}`,
        course_code: `DRAFT${stamp}`,
        subject_domain: "mathematics",
      },
      tokenA
    );
    expect(draft.ok).toBe(true);
    const draftId = draft.json.id;

    const published = await apiCall(
      "post",
      "/api/courses",
      {
        title: `Open Course ${stamp}`,
        course_code: `OPEN${stamp}`,
        subject_domain: "mathematics",
      },
      tokenA
    );
    expect(published.ok).toBe(true);
    const publishedId = published.json.id;
    await apiCall("post", `/api/courses/${publishedId}/publish`, undefined, tokenA);

    // Student B tries to reach the unpublished course directly.
    await signInAs(page, emailB, password);
    await page.goto(`/courses/${draftId}`);
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("heading", { name: "Course unavailable" })
    ).toBeVisible();

    // Student B can view the published course but cannot edit/publish it (owner-only).
    await page.goto(`/courses/${publishedId}`);
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("heading", { name: `Open Course ${stamp}` })
    ).toBeVisible();
    await expect(page.getByRole("button", { name: "Publish" })).not.toBeVisible();
    await expect(page.getByRole("button", { name: "Unpublish" })).not.toBeVisible();
    await expect(page.getByRole("button", { name: "Add topic" })).not.toBeVisible();
  });
});
