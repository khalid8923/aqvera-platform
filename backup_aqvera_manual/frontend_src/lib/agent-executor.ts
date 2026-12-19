// AI Agent Action Executor
// Client-side executor for AI agent actions.

import { useRouter } from "next/navigation";
import { useAuth } from "@/components/AuthContext";
import type {
  AgentAction,
  AgentActionResult,
  AgentContext,
  OpenCourseParams,
  OpenLessonParams,
  ResumeLearningParams,
  CreateStudyPlanParams,
  CreateFlashcardsParams,
  CreateQuizParams,
  SaveBookmarkParams,
} from "@/lib/agent-actions";
import { isNavigationAction, requiresConfirmation } from "@/lib/agent-actions";

export function useAgentActionExecutor() {
  const router = useRouter();
  const { apiFetch, isAuthenticated, user } = useAuth();

  const getContext = (): AgentContext => ({
    currentRoute: typeof window !== "undefined" ? window.location.pathname : "/",
    currentCourseId: null, // Will be populated by caller
    currentLessonId: null,
    currentLessonTitle: null,
    userId: user?.id ?? null,
    isAuthenticated,
  });

  const executeAction = async (
    action: AgentAction,
    context?: Partial<AgentContext>
  ): Promise<AgentActionResult> => {
    const fullContext = { ...getContext(), ...context };

    // Handle navigation actions client-side
    if (isNavigationAction(action)) {
      return executeNavigationAction(action, fullContext);
    }

    // Handle creation actions via API
    if (requiresConfirmation(action)) {
      return executeCreationAction(action, fullContext);
    }

    // Default: try API
    return executeApiAction(action, fullContext);
  };

  const executeNavigationAction = async (
    action: AgentAction,
    context: AgentContext
  ): Promise<AgentActionResult> => {
    try {
      switch (action.type) {
        case "open_course": {
          const { courseId } = action.payload as unknown as OpenCourseParams;
          if (!courseId) throw new Error("Course ID required");
          router.push(`/courses/${courseId}`);
          return { success: true, action: action.type, navigationUrl: `/courses/${courseId}` };
        }

        case "open_lesson": {
          const { courseId, lessonId } = action.payload as unknown as OpenLessonParams;
          if (!courseId || !lessonId) throw new Error("Course ID and Lesson ID required");
          router.push(`/courses/${courseId}/lessons/${lessonId}`);
          return { success: true, action: action.type, navigationUrl: `/courses/${courseId}/lessons/${lessonId}` };
        }

        case "resume_learning": {
          const { courseId } = action.payload as unknown as ResumeLearningParams;
          if (courseId) {
            router.push(`/courses/${courseId}`);
            return { success: true, action: action.type, navigationUrl: `/courses/${courseId}` };
          }
          // Navigate to dashboard to show continue learning
          router.push("/dashboard");
          return { success: true, action: action.type, navigationUrl: "/dashboard" };
        }

        case "open_dashboard":
          router.push("/dashboard");
          return { success: true, action: action.type, navigationUrl: "/dashboard" };

        case "get_learning_progress":
          router.push("/progress");
          return { success: true, action: action.type, navigationUrl: "/progress" };

        case "open_assessments":
          router.push("/assessments");
          return { success: true, action: action.type, navigationUrl: "/assessments" };

        case "open_academic_tool": {
          const { toolId } = action.payload as { toolId: string };
          if (!toolId) throw new Error("Tool ID required");
          router.push(`/tools/${toolId}`);
          return { success: true, action: action.type, navigationUrl: `/tools/${toolId}` };
        }

        case "open_settings":
          router.push("/settings");
          return { success: true, action: action.type, navigationUrl: "/settings" };

        case "open_course_library":
          router.push("/courses");
          return { success: true, action: action.type, navigationUrl: "/courses" };

        case "open_sections":
          router.push("/sections");
          return { success: true, action: action.type, navigationUrl: "/sections" };

        case "continue_last_course":
          router.push("/dashboard");
          return { success: true, action: action.type, navigationUrl: "/dashboard" };

        case "search_courses":
          // This is a search action, not direct navigation
          return executeApiAction(action, context);

        case "search_academic_tools":
          return executeApiAction(action, context);

        case "open_user_notes":
          router.push("/notes");
          return { success: true, action: action.type, navigationUrl: "/notes" };

        default:
          return { success: false, action: action.type, error: `Unknown navigation action: ${action.type}` };
      }
    } catch (error) {
      return {
        success: false,
        action: action.type,
        error: error instanceof Error ? error.message : "Navigation failed",
      };
    }
  };

  const executeCreationAction = async (
    action: AgentAction,
    context: AgentContext
  ): Promise<AgentActionResult> => {
    if (!context.isAuthenticated) {
      return { success: false, action: action.type, error: "Authentication required" };
    }

    try {
      switch (action.type) {
        case "create_study_plan": {
          const params = action.payload as unknown as CreateStudyPlanParams;
          const res = await apiFetch("/api/agent/study-plan", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(params),
          });
          if (!res.ok) throw new Error("Could not create study plan");
          const data = await res.json();
          return { success: true, action: action.type, data };
        }

        case "create_flashcards": {
          const params = action.payload as unknown as CreateFlashcardsParams;
          const res = await apiFetch("/api/agent/flashcards", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(params),
          });
          if (!res.ok) throw new Error("Could not create flashcards");
          const data = await res.json();
          return { success: true, action: action.type, data };
        }

        case "create_quiz": {
          const params = action.payload as unknown as CreateQuizParams;
          const res = await apiFetch("/api/agent/quiz", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(params),
          });
          if (!res.ok) throw new Error("Could not create quiz");
          const data = await res.json();
          return { success: true, action: action.type, data };
        }

        case "save_bookmark": {
          const params = action.payload as unknown as SaveBookmarkParams;
          const res = await apiFetch("/api/agent/bookmark", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(params),
          });
          if (!res.ok) throw new Error("Could not save bookmark");
          const data = await res.json();
          return { success: true, action: action.type, data };
        }

        default:
          return { success: false, action: action.type, error: `Unknown creation action: ${action.type}` };
      }
    } catch (error) {
      return {
        success: false,
        action: action.type,
        error: error instanceof Error ? error.message : "Action failed",
      };
    }
  };

  const executeApiAction = async (
    action: AgentAction,
    context: AgentContext
  ): Promise<AgentActionResult> => {
    if (!context.isAuthenticated) {
      return { success: false, action: action.type, error: "Authentication required" };
    }

    try {
      const res = await apiFetch("/api/agent/action", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, context }),
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || "Action failed");
      }

      return (await res.json()) as AgentActionResult;
    } catch (error) {
      return {
        success: false,
        action: action.type,
        error: error instanceof Error ? error.message : "Action failed",
      };
    }
  };

  return { executeAction, getContext };
}