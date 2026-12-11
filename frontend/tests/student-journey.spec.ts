import { test, expect, type APIRequestContext, type Page } from "@playwright/test";

const BASE = "http://localhost:3000";

async function registerAndLogin(request: APIRequestContext, email: string, password: string) {
  await request.post(`${BASE}/api/auth/register`, {
    data: { email, password, full_name: "E2E Test User" },
  });
  const res = await request.post(`${BASE}/api/auth/login`, {
    data: { email, password },
  });
  expect(res.ok()).toBeTruthy();
  return (await res.json()).access_token;
}

async function authenticate(page: Page, token: string) {
  await page.goto(BASE);
  await page.evaluate((t: string) => {
    localStorage.setItem("aqvera_access_token", t);
    localStorage.setItem("aqvera_refresh_token", t);
  }, token);
  await page.goto(`${BASE}/dashboard`);
}

async function createCourse(request: APIRequestContext, token: string, title = "E2E Course") {
  const res = await request.post(`${BASE}/api/courses`, {
    headers: { Authorization: `Bearer ${token}` },
    data: { title, subject_domain: "mathematics" },
  });
  expect(res.ok()).toBeTruthy();
  return (await res.json()).id;
}

async function createTopic(request: APIRequestContext, token: string, courseId: number, title = "Algebra") {
  const res = await request.post(`${BASE}/api/study/courses/${courseId}/topics`, {
    headers: { Authorization: `Bearer ${token}` },
    data: { title },
  });
  expect(res.ok()).toBeTruthy();
  return (await res.json()).id;
}

async function createLesson(request: APIRequestContext, token: string, courseId: number, topicId: number, title = "Linear equations") {
  const res = await request.post(`${BASE}/api/courses/${courseId}/lessons`, {
    headers: { Authorization: `Bearer ${token}` },
    data: { title, topic_id: topicId },
  });
  expect(res.ok()).toBeTruthy();
  return (await res.json()).id;
}

async function enroll(request: APIRequestContext, token: string, courseId: number) {
  const res = await request.post(`${BASE}/api/courses/enrollments`, {
    headers: { Authorization: `Bearer ${token}` },
    data: { course_id: courseId },
  });
  expect(res.ok()).toBeTruthy();
}

async function completeOnboardingViaAPI(request: APIRequestContext, token: string) {
  const steps = [
    "education",
    "academic-info",
    "interests",
    "learning-goals",
    "learning-preferences",
    "study-habits",
  ];
  for (const step of steps) {
    await request.post(`${BASE}/api/student/onboarding/save`, {
      headers: { Authorization: `Bearer ${token}` },
      data: { step },
    });
  }
  const complete = await request.post(`${BASE}/api/student/onboarding/complete`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(complete.ok()).toBeTruthy();
}

interface QuizQuestion {
  question_type: string;
  correct_answer: string;
  options?: string;
}

interface AnswerPayload {
  selected_option?: string;
  answer_text?: string;
}

function buildAnswerPayload(question: QuizQuestion, mode: "correct" | "incorrect"): AnswerPayload {
  const type = question.question_type;
  const correct = question.correct_answer;
  let options: string[] = [];
  if (question.options) {
    try {
      options = JSON.parse(question.options);
    } catch {
      options = [];
    }
  }
  const wrongOption = options.find((o: string) => o !== correct) ?? correct;
  const opposite = correct === "true" ? "false" : correct === "false" ? "true" : correct;
  if (mode === "correct") {
    if (type === "multiple_choice" || type === "true_false") return { selected_option: correct };
    if (type === "numerical") return { answer_text: String(correct) };
    return { answer_text: String(correct ?? "correct answer") };
  }
  if (type === "multiple_choice" || type === "true_false") return { selected_option: wrongOption };
  if (type === "numerical") return { answer_text: correct != null ? String(Number(correct) + 1) : "0" };
  return { answer_text: "incorrect response" };
}

test.describe("Student onboarding journey", () => {
  test("new student signs in and is redirected to onboarding", async ({ page, request }) => {
    const email = `new_${Date.now()}@example.com`;
    const token = await registerAndLogin(request, email, "Secret123!");

    await authenticate(page, token);
    await expect(page).toHaveURL(`${BASE}/onboarding`);
    await expect(page.getByText("Academic onboarding")).toBeVisible();
  });

  test("progress survives refresh and completed student is not redirected again", async ({
    page,
    request,
  }) => {
    const email = `refresh_${Date.now()}@example.com`;
    const token = await registerAndLogin(request, email, "Secret123!");
    await completeOnboardingViaAPI(request, token);

    await authenticate(page, token);
    await expect(page).not.toHaveURL(`${BASE}/onboarding`);

    await page.reload();
    await expect(page).not.toHaveURL(`${BASE}/onboarding`);
  });
});

test.describe("Settings profile edit", () => {
  test("student edits the academic profile in Settings", async ({ request }) => {
    const email = `settings_${Date.now()}@example.com`;
    const token = await registerAndLogin(request, email, "Secret123!");
    await completeOnboardingViaAPI(request, token);

    const res = await request.put(`${BASE}/api/student/profile`, {
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      data: { country: "Egypt" },
    });
    expect(res.ok()).toBeTruthy();

    const getRes = await request.get(`${BASE}/api/student/profile`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(getRes.ok()).toBeTruthy();
    const profile = await getRes.json();
    expect(profile.country).toBe("Egypt");
  });
});

test.describe("Adaptive teaching journey", () => {
  test("full adaptive loop with correct and incorrect answers", async ({ page, request }) => {
    const email = `adaptive_${Date.now()}@example.com`;
    const token = await registerAndLogin(request, email, "Secret123!");
    await completeOnboardingViaAPI(request, token);

    const courseId = await createCourse(request, token);
    const topicId = await createTopic(request, token, courseId);
    const lessonId = await createLesson(request, token, courseId, topicId);
    await enroll(request, token, courseId);

    await authenticate(page, token);

    // Start an adaptive teaching session
    const start = await request.post(`${BASE}/api/adaptive/session`, {
      headers: { Authorization: `Bearer ${token}` },
      data: { course_id: courseId, lesson_id: lessonId, mode: "standard" },
    });
    expect(start.ok()).toBeTruthy();
    const sessionId = (await start.json()).session_id;

    // Receive a comprehension question and explanation
    // The first question call moves understand -> teach; the second yields the question.
    interface AdaptiveQuestionResponse {
  question?: {
    question_type: string;
    correct_answer: string;
    options?: string;
  };
}

let questionData: AdaptiveQuestionResponse | null = null;
    for (let i = 0; i < 2; i++) {
      const questionRes = await request.get(`${BASE}/api/adaptive/session/${sessionId}/question`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      expect(questionRes.ok()).toBeTruthy();
      questionData = (await questionRes.json()) as AdaptiveQuestionResponse;
      if (questionData.question) break;
    }
    expect(questionData!.question).toBeTruthy();

    // Submit an incorrect answer
    const incorrectPayload = buildAnswerPayload(questionData!.question!, "incorrect");
    const incorrectRes = await request.post(`${BASE}/api/adaptive/session/${sessionId}/answer`, {
      headers: { Authorization: `Bearer ${token}` },
      data: incorrectPayload,
    });
    expect(incorrectRes.ok()).toBeTruthy();
    const incorrectData = await incorrectRes.json();
    // An incorrect / undetermined answer is never treated as correct
    expect(incorrectData.is_correct).not.toBe(true);
    // When a definite incorrect diagnosis is made, an adapted explanation follows
    if (incorrectData.is_correct === false) {
      expect(incorrectData.adapted_explanation).toBeTruthy();
    }

    // Submit a correct answer (when the question carries a verified key)
    const correctPayload = buildAnswerPayload(questionData!.question!, "correct");
    const correctRes = await request.post(`${BASE}/api/adaptive/session/${sessionId}/answer`, {
      headers: { Authorization: `Bearer ${token}` },
      data: correctPayload,
    });
    expect(correctRes.ok()).toBeTruthy();
    const correctData = await correctRes.json();
    if (questionData!.question!.correct_answer) {
      expect(correctData.is_correct).toBe(true);
    }

    // Complete the session
    const completeRes = await request.post(`${BASE}/api/adaptive/session/${sessionId}/complete`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(completeRes.ok()).toBeTruthy();
  });

  test("second student cannot access first student's adaptive session", async ({ page, request }) => {
    const emailA = `studentA_${Date.now()}@example.com`;
    const tokenA = await registerAndLogin(request, emailA, "Secret123!");
    await completeOnboardingViaAPI(request, tokenA);
    const courseIdA = await createCourse(request, tokenA, "Student A Course");
    const topicIdA = await createTopic(request, tokenA, courseIdA, "Algebra");
    const lessonIdA = await createLesson(request, tokenA, courseIdA, topicIdA);
    await enroll(request, tokenA, courseIdA);

    const startA = await request.post(`${BASE}/api/adaptive/session`, {
      headers: { Authorization: `Bearer ${tokenA}` },
      data: { course_id: courseIdA, lesson_id: lessonIdA, mode: "standard" },
    });
    expect(startA.ok()).toBeTruthy();
    const sessionIdA = (await startA.json()).session_id;

    const emailB = `studentB_${Date.now()}@example.com`;
    const tokenB = await registerAndLogin(request, emailB, "Secret123!");
    await completeOnboardingViaAPI(request, tokenB);

    // Student B must not read student A's session
    const resB = await request.get(`${BASE}/api/adaptive/session/${sessionIdA}/question`, {
      headers: { Authorization: `Bearer ${tokenB}` },
    });
    expect(resB.ok()).toBeFalsy();
  });
});
