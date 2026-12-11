import { Page, request } from "@playwright/test";

const BASE_URL = "http://localhost:3000";
const AUDIT_EMAIL = "ux-audit@aqvera.dev";
const AUDIT_PASSWORD = "ux-audit-password-1";

interface Tokens {
  access_token: string;
  refresh_token: string;
}

interface AuditCourse {
  id: number;
  title: string;
}

async function getTokens(): Promise<Tokens> {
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
      throw new Error(`Could not authenticate the audit user (${res.status()}): ${await res.text()}`);
    }
    return (await res.json()) as Tokens;
  } finally {
    await api.dispose();
  }
}

export async function signIn(page: Page): Promise<void> {
  const tokens = await getTokens();
  await page.addInitScript(
    ([accessToken, refreshToken]) => {
      localStorage.setItem("aqvera_access_token", accessToken);
      localStorage.setItem("aqvera_refresh_token", refreshToken);
    },
    [tokens.access_token, tokens.refresh_token]
  );
}

export async function signInAs(
  page: Page,
  email: string,
  password: string
): Promise<void> {
  const api = await request.newContext({ baseURL: BASE_URL });
  try {
    await api.post("/api/auth/register", {
      data: { email, password, full_name: "E2E User" },
    });
    const res = await api.post("/api/auth/login", {
      data: { email, password },
    });
    if (!res.ok()) {
      throw new Error(`Could not authenticate ${email} (${res.status()}): ${await res.text()}`);
    }
    const tokens = (await res.json()) as Tokens;
    await page.addInitScript(
      ([accessToken, refreshToken]) => {
        localStorage.setItem("aqvera_access_token", accessToken);
        localStorage.setItem("aqvera_refresh_token", refreshToken);
      },
      [tokens.access_token, tokens.refresh_token]
    );
  } finally {
    await api.dispose();
  }
}

export async function getAuditCourse(): Promise<AuditCourse> {
  const tokens = await getTokens();
  const api = await request.newContext({
    baseURL: BASE_URL,
    extraHTTPHeaders: { Authorization: `Bearer ${tokens.access_token}` },
  });
  try {
    const listRes = await api.get("/api/courses?limit=500");
    if (!listRes.ok()) {
      throw new Error(`Could not list audit courses (${listRes.status()})`);
    }
    const courses = (await listRes.json()) as Array<AuditCourse & { course_code?: string }>;
    const existing = courses.find((course) => course.course_code === "UXA101");
    if (existing) return { id: existing.id, title: existing.title };

    const createRes = await api.post("/api/courses", {
      data: {
        title: "General Calculus",
        course_code: "UXA101",
        university: "AQVERA Demo University",
        department: "Mathematics",
        semester: "Fall 2026",
        description:
          "Limits, derivatives, and integrals with weekly problem sets and guided practice.",
        subject_domain: "mathematics",
        primary_language: "en",
      },
    });
    if (!createRes.ok()) {
      throw new Error(`Could not create the audit course (${createRes.status()})`);
    }
    const created = (await createRes.json()) as AuditCourse;
    return { id: created.id, title: created.title };
  } finally {
    await api.dispose();
  }
}
