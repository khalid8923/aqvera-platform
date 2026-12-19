// AI Agent Action Types
// This file defines the typed actions that the AQVERA AI agent can execute.

export type AgentActionType =
  | "search_courses"
  | "open_course"
  | "open_lesson"
  | "resume_learning"
  | "open_dashboard"
  | "get_learning_progress"
  | "open_assessments"
  | "search_academic_tools"
  | "open_academic_tool"
  | "create_study_plan"
  | "create_flashcards"
  | "create_quiz"
  | "save_bookmark"
  | "open_user_notes"
  | "open_settings"
  | "open_course_library"
  | "open_sections"
  | "continue_last_course";

export interface AgentAction {
  type: AgentActionType;
  payload: Record<string, unknown>;
}

export interface AgentActionResult {
  success: boolean;
  action: AgentActionType;
  data?: unknown;
  error?: string;
  navigationUrl?: string;
}

export interface AgentContext {
  currentRoute: string;
  currentCourseId: number | null;
  currentLessonId: number | null;
  currentLessonTitle: string | null;
  userId: number | null;
  isAuthenticated: boolean;
}

// Action parameter schemas
export interface SearchCoursesParams {
  query?: string;
  domain?: string;
  difficulty?: "beginner" | "intermediate" | "advanced";
  language?: string;
}

export interface OpenCourseParams {
  courseId: number;
}

export interface OpenLessonParams {
  courseId: number;
  lessonId: number;
}

export interface ResumeLearningParams {
  courseId?: number;
}

export interface CreateStudyPlanParams {
  goal: string;
  currentLevel: "beginner" | "intermediate" | "advanced";
  targetLevel: "beginner" | "intermediate" | "advanced";
  durationWeeks: number;
  availableHoursPerWeek: number;
  interests: string[];
}

export interface CreateFlashcardsParams {
  courseId: number;
  topic?: string;
  count?: number;
}

export interface CreateQuizParams {
  courseId: number;
  lessonId?: number;
  topic?: string;
  questionCount?: number;
}

export interface SaveBookmarkParams {
  courseId: number;
  lessonId?: number;
  timestampSeconds?: number;
  note?: string;
}

// Action type guards
export function isNavigationAction(action: AgentAction): boolean {
  return [
    "open_course",
    "open_lesson",
    "resume_learning",
    "open_dashboard",
    "open_assessments",
    "open_academic_tool",
    "open_settings",
    "open_course_library",
    "open_sections",
    "continue_last_course",
  ].includes(action.type);
}

export function isCreationAction(action: AgentAction): boolean {
  return [
    "create_study_plan",
    "create_flashcards",
    "create_quiz",
    "save_bookmark",
  ].includes(action.type);
}

export function requiresConfirmation(action: AgentAction): boolean {
  return [
    "create_study_plan",
    "create_flashcards",
    "create_quiz",
    "save_bookmark",
  ].includes(action.type);
}