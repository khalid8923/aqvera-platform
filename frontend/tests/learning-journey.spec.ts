import { test, expect, request } from "@playwright/test";
import { signIn } from "./support/auth";

test.use({ baseURL: "http://localhost:3000" });

const BASE_URL = "http://localhost:3000";
const AUDIT_EMAIL = "ux-audit@aqvera.dev";
const AUDIT_PASSWORD = "ux-audit-password-1";

async function getTokens() {
  const api = await request.newContext({ baseURL: BASE_URL });
  try {
    let res = await api.post("/api/auth/register", {
      data: { email: AUDIT_EMAIL, password: AUDIT_PASSWORD, full_name: "UX Audit" },
    });
    if (!res.ok()) {
      res = await api.post("/api/auth/login", {
        data: { email: AUDIT_EMAIL, password: AUDIT_PASSWORD },
      });
    }
    if (!res.ok()) {
      throw new Error(`Could not authenticate (${res.status()}): ${await res.text()}`);
    }
    return (await res.json()) as { access_token: string; refresh_token: string };
  } finally {
    await api.dispose();
  }
}

async function ensureJourneyContent() {
  const tokens = await getTokens();
  const api = await request.newContext({
    baseURL: BASE_URL,
    extraHTTPHeaders: { Authorization: `Bearer ${tokens.access_token}` },
  });
  try {
    const suffix = Date.now().toString(36);
    const courseRes = await api.post("/api/courses", {
      data: {
        title: `Journey Course ${suffix}`,
        course_code: `JNY${suffix}`,
        subject_domain: "mathematics",
        difficulty_level: "beginner",
        estimated_hours: 2,
        prerequisites: "None",
        learning_outcomes: "Understand the basics.",
        teaching_format: "self_paced",
        resources: "Intro text, Ch. 1",
        description: "A course for the end-to-end journey test.",
      },
    });
    if (!courseRes.ok()) {
      throw new Error(`Could not create journey course (${courseRes.status()})`);
    }
    const course = (await courseRes.json()) as { id: number; title: string };

    // Publish the course so it's visible to students
    const publishRes = await api.post(`/api/courses/${course.id}/publish`);
    if (!publishRes.ok()) {
      throw new Error(`Could not publish journey course (${publishRes.status()})`);
    }

    const topicsRes = await api.get(`/api/study/courses/${course.id}/topics`);
    if (!topicsRes.ok()) {
      throw new Error(`Could not list topics (${topicsRes.status()})`);
    }
    const topics = (await topicsRes.json()) as Array<{ id: number }>;
    let topicId: number;
    if (topics.length === 0) {
      const createTopic = await api.post(`/api/study/courses/${course.id}/topics`, {
        data: { title: "First topic", description: "The first topic", order_index: 0 },
      });
      if (!createTopic.ok()) {
        throw new Error(`Could not create topic (${createTopic.status()})`);
      }
      const topicData = (await createTopic.json()) as { id: number };
      topicId = topicData.id;
    } else {
      topicId = topics[0].id;
    }

    const lessonsRes = await api.get(`/api/courses/${course.id}/lessons`);
    if (!lessonsRes.ok()) {
      throw new Error(`Could not list lessons (${lessonsRes.status()})`);
    }
    const lessons = (await lessonsRes.json()) as Array<{ id: number }>;
    let lessonId: number;
    if (lessons.length === 0) {
      const createLesson = await api.post(`/api/courses/${course.id}/lessons`, {
        data: {
          topic_id: topicId,
          title: "First lesson",
          content:
            "# Introduction\n\nThis lesson covers the core concepts of the topic.\n\n```python\nprint(\"hello world\")\n```\n\n> Remember to practise daily.",
          order_index: 0,
          estimated_minutes: 15,
        },
      });
      if (!createLesson.ok()) {
        throw new Error(`Could not create lesson (${createLesson.status()})`);
      }
      const lessonData = (await createLesson.json()) as { id: number };
      lessonId = lessonData.id;
    } else {
      lessonId = lessons[0].id;
    }

    return { courseId: course.id, courseTitle: course.title, lessonId };
  } finally {
    await api.dispose();
  }
}

test.describe("AQVERA Learning Journey (E2E)", () => {
  test("discovers courses, enrols, studies a lesson, records progress, and resumes", async ({
    page,
  }) => {
    const { courseId, courseTitle } = await ensureJourneyContent();
    await signIn(page);

    // Discover: open the course library and confirm the course is listed.
    await page.goto("/courses");
    await page.waitForLoadState("networkidle");
    await expect(page.locator("main").getByText(courseTitle)).toBeVisible();

    // Course detail: syllabus, details, and start learning.
    await page.goto(`/courses/${courseId}`);
    await page.waitForLoadState("networkidle");
    await expect(page.locator("main").getByRole("heading", { name: courseTitle })).toBeVisible();
    await expect(page.locator("main").getByText("First lesson", { exact: true })).toBeVisible();
    await expect(
      page.locator("main").getByRole("button", { name: /Start learning/ })
    ).toBeVisible();

    // Start learning enrols the student and opens the first lesson.
    await page.locator("main").getByRole("button", { name: /Start learning/ }).click();
    await page.waitForURL(/lessons/);
    await page.waitForLoadState("networkidle");
    await expect(page.locator("#lesson-content-heading")).toHaveText("First lesson");
    await expect(page.locator("main").getByText("This lesson covers the core concepts of the topic.")).toBeVisible();
    await expect(page.locator("main pre code")).toContainText("print(\"hello world\")");
    await expect(page.locator("main").getByText("Remember to practise daily.")).toBeVisible();

    // Mark the lesson complete and confirm progress is recorded.
    await page.locator("main").getByRole("button", { name: /Mark complete/ }).click();
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("button", { name: /Marked complete/ })
    ).toBeVisible();

    // AI Tutor: open the companion with lesson context and choose an explanation style.
    await page.locator("main").getByRole("button", { name: /Ask AI tutor/ }).click();
    await expect(page.getByText("About this lesson: First lesson")).toBeVisible();
    // The lesson page and the companion panel both offer prompt chips; the
    // companion renders last and is the one wired to #ai-companion-input.
    const explainSimply = page.getByRole("button", { name: /Explain simply/ }).last();
    await expect(explainSimply).toBeVisible();
    await explainSimply.click();
    await expect(page.locator("#ai-companion-input")).toHaveValue(
      "Explain this lesson in simple terms, as if I'm new to the topic."
    );

    // Refresh to confirm progress persists and resume works.
    await page.reload();
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("button", { name: /Marked complete/ })
    ).toBeVisible();
  });

  test("progress page shows continue learning for an enrolled course", async ({
    page,
  }) => {
    const { courseId } = await ensureJourneyContent();
    await signIn(page);

    // Enrol via the course page.
    await page.goto(`/courses/${courseId}`);
    await page.waitForLoadState("networkidle");
    await page.locator("main").getByRole("button", { name: /Start learning/ }).click();
    await page.waitForLoadState("networkidle");

    // Progress page lists the course with Continue learning.
    await page.goto("/progress");
    await page.waitForLoadState("networkidle");
    await expect(
      page.locator("main").getByRole("heading", { name: /Continue learning/ })
    ).toBeVisible();
  });

  test("course detail shows empty state when there are no lessons", async ({ page }) => {
    const tokens = await getTokens();
    const api = await request.newContext({
      baseURL: BASE_URL,
      extraHTTPHeaders: { Authorization: `Bearer ${tokens.access_token}` },
    });
    try {
      const suffix = Date.now().toString(36);
      const res = await api.post("/api/courses", {
        data: {
          title: `Empty Course ${suffix}`,
          course_code: `EMP${suffix}`,
          subject_domain: "history",
        },
      });
      if (!res.ok()) {
        throw new Error(`Could not create empty course (${res.status()})`);
      }
      const course = (await res.json()) as { id: number };

      // Publish the course so it's visible to students
      const publishRes = await api.post(`/api/courses/${course.id}/publish`);
      if (!publishRes.ok()) {
        throw new Error(`Could not publish empty course (${publishRes.status()})`);
      }
      await signIn(page);
      await page.goto(`/courses/${course.id}`);
      // Wait for the syllabus section to load, then check for empty state
      await expect(page.locator("main").getByRole("heading", { name: /Syllabus/ })).toBeVisible({ timeout: 10000 });
      await expect(page.locator("main").getByText("No lessons recorded yet")).toBeVisible({ timeout: 10000 });
    } finally {
      await api.dispose();
    }
  });
});
