import { render, screen, fireEvent } from "@testing-library/react";
import { LessonPage } from "../[id]/lessons/[lessonId]/page";
import { makeAdaptiveLearningApi } from "@/lib/api";
import type { Lesson } from "@/lib/types";

jest.mock("@/lib/api", () => ({
  useAdaptiveLearningApi: () => ({
    apiFetch: jest.fn(),
  }),
});

const mockLesson = {
  id: 1,
  topic_id: 1,
  order_index: 1,
  title: "Introduction to Variables",
  content_file: "lesson-01-variables.md",
  content_type: "text",
  estimated_minutes: 15,
  objectives: ["LO-PROG-01"],
  assessments: [],
  sources: ["crowell-mechanics"],
  is_published: true,
  status: "published",
  version: "1.0.0",
  language: "en",
  rtl: false,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

const mockCourse = {
  id: 1,
  title: "Introduction to Programming",
  subject_domain: "programming",
  domain_key: "programming",
  modules: [],
  topics: [],
  lessons: [mockLesson],
  is_published: true,
  is_archived: false,
  owner_id: 1,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

describe("LessonPage", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders lesson title and content", async () => {
    (apiFetch as jest.Mock).mockResolvedValueOnce({ ok: true, json: () => Promise.resolve(mockCourse) });
    (apiFetch as jest.Mock).mockResolvedValueOnce({ ok: true, json: () => Promise.resolve(mockLesson) });

    render(<LessonPage params={{ courseId: "1", lessonId: "1" }} />);

    expect(await screen.findByText("Introduction to Variables")).toBeInTheDocument();
  });

  it("shows loading state initially", async () => {
    (apiFetch as jest.Mock).mockReturnValue(new Promise(() => {}));

    render(<LessonPage params={{ courseId: "1", lessonId: "1" }} />);

    expect(screen.getByText(/Loading lesson/)).toBeInTheDocument();
  });

  it("shows error when course not found", async () => {
    (apiFetch as jest.Mock).mockRejectedValueOnce(new Error("Not found"));

    render(<LessonPage params={{ courseId: "1", lessonId: "1" }} />);

    expect(await screen.findByText(/Unable to load lesson/)).toBeInTheDocument();
  });
});
