/* Typed API client for the Universal Adaptive Learning Engine (TASK 1).

Endpoints are reached through the existing `apiFetch` from `useAuth()`, which
already attaches the bearer token and handles token refresh. The Next.js rewrite
maps `/api/:path*` to the backend root, so backend routes registered at
`/domains`, `/diagnostic`, `/learning-paths`, `/ai/tutor/ask`, etc. are called
as `/api/domains`, `/api/diagnostic/...`, and so on.

No provider credentials or secrets are ever sent to the frontend.
*/

import type { TrackRead, Course } from "@/lib/types";
import type { IDEContext } from "@/lib/ide";

export type DomainCoverage = {
  key: string;
  label: string;
  description: string | null;
  is_active: boolean;
  verified_sources: number;
  ingested_sources: number;
  total_chunks: number;
  total_concepts: number;
  is_complete: boolean;
};

export type DomainList = {
  domains: DomainCoverage[];
  total: number;
};

export type DomainDetail = DomainCoverage & {
  tracks: TrackRead[];
};

export type ConceptRead = {
  id: number;
  key: string;
  label: string;
  description: string | null;
  difficulty_level: string;
  order_index: number;
  prerequisites: Array<{
    prerequisite_concept_id: number;
    prerequisite_key: string | null;
    prerequisite_label: string | null;
    requirement_type: string;
  }>;
};

export type SubjectRead = {
  id: number;
  key: string;
  label: string;
  description: string | null;
  order_index: number;
  concepts: ConceptRead[];
};

export type DiagnosticStartRequest = {
  domain_key: string;
  educational_background?: string | null;
  self_assessment?: string | null;
};

export type DiagnosticQuestionResponse = {
  question_id: number;
  concept_key: string | null;
  concept_label: string | null;
  question_text: string;
  question_type: string;
  options: string[] | null;
  difficulty: string;
  order_index: number;
};

export type DiagnosticNextResponse = {
  session_id: number;
  status: string;
  question: DiagnosticQuestionResponse | null;
  completed: boolean;
  result: DiagnosticResultResponse | null;
  message: string;
};

export type DiagnosticAnswerSubmit = {
  session_id: number;
  answer_text?: string | null;
  selected_option?: string | null;
};

export type DiagnosticResultResponse = {
  session_id: number;
  level: string;
  confidence: number;
  strengths: string[];
  weaknesses: string[];
  misconceptions: string[];
  missing_prerequisites: string[];
  concept_levels: Record<string, string>;
  assessed_count: number;
};

export type PathStepResponse = {
  step_id: number;
  concept_key: string | null;
  concept_label: string | null;
  subject_label: string | null;
  step_type: string;
  order_index: number;
  rationale: string | null;
  mastery_threshold: number;
  status: string;
};

export type LearningPathResponse = {
  path_id: number;
  domain_key: string;
  domain_label: string;
  starting_level: string;
  status: string;
  title: string;
  description: string | null;
  steps: PathStepResponse[];
  prerequisite_gaps: string[];
  mastery_requirement: number;
};

export type LearningPathGenerateRequest = {
  domain_key: string;
  diagnostic_result_id?: number | null;
};

export type StepOutcomeRequest = {
  path_id: number;
  step_id: number;
  mastered: boolean;
  score?: number | null;
};

export type StepOutcomeResponse = {
  path_id: number;
  step_id: number;
  step_status: string;
  mastered: boolean;
  revision: { reason: string; trigger: string } | null;
};

export type ConceptMasteryResponse = {
  concept_key: string;
  concept_label: string;
  difficulty_level: string;
  estimated_mastery: number;
  confidence: number;
  evidence_count: number;
  mastery_state: string;
};

/* ---- Public course catalog (discovery, no account required) ---- */

export type PublicCourseRead = {
  id: number;
  title: string;
  course_code?: string | null;
  subject_domain?: string | null;
  description?: string | null;
  difficulty_level?: string | null;
  estimated_hours?: number | null;
  is_published: boolean;
  is_archived: boolean;
  owner_id: number;
  created_at: string;
  updated_at: string;
};

/* ---- AI tutor / conversation ---- */

export type ConversationRead = {
  id: number;
  title: string;
  course_id: number | null;
  owner_id: number;
  created_at: string;
  updated_at: string;
};

export type ConversationCreate = {
  title: string;
  course_id?: number | null;
};

export type ChatMessageSource = {
  document_id?: string | null;
  document_title: string;
  section: string | null;
  page: number | null;
  slide: number | null;
  evidence_id: number | null;
  chunk_id: number | null;
  source_key: string | null;
  version_id: number | null;
  url: string | null;
  license_name: string | null;
  verification_status: string | null;
  citation_id: string | null;
};

export type ChatMessage = {
  id: number | string;
  role: "user" | "assistant";
  content: string;
  conversation_id: number;
  sources: ChatMessageSource[];
  evidence_type: string | null;
  provider: string | null;
  model: string | null;
  status: string;
  created_at: string;
};

export type AiStatus = {
  configured: boolean;
  provider: string | null;
  model: string | null;
  message: string;
};

export type VoiceStatus = {
  stt: boolean;
  tts: boolean;
};

async function json<T>(res: Response): Promise<T> {
  const contentType = res.headers.get("content-type") ?? "";
  if (!contentType.includes("application/json")) {
    const text = await res.text();
    throw new Error(text || `Unexpected response (${res.status})`);
  }
  return (await res.json()) as T;
}

export interface AdaptiveLearningApi {
  listDomains(): Promise<DomainList>;
  getDomain(key: string): Promise<DomainDetail>;
  getDomainSubjects(key: string): Promise<SubjectRead[]>;
  getDomainConcepts(key: string): Promise<ConceptRead[]>;
  listDomainTracks(domainKey: string): Promise<TrackRead[]>;
  getDomainTrack(domainKey: string, trackKey: string): Promise<TrackRead>;
  startDiagnostic(
    req: DiagnosticStartRequest,
  ): Promise<DiagnosticNextResponse>;
  submitDiagnosticAnswer(
    sessionId: number,
    answer: DiagnosticAnswerSubmit,
  ): Promise<DiagnosticNextResponse>;
  getDiagnosticResult(sessionId: number): Promise<DiagnosticResultResponse>;
  getLatestDiagnosticResult(
    domainKey: string,
  ): Promise<DiagnosticResultResponse>;
  generateLearningPath(
    req: LearningPathGenerateRequest,
  ): Promise<LearningPathResponse>;
  getLearningPath(pathId: number): Promise<LearningPathResponse>;
  getNextStep(pathId: number): Promise<PathStepResponse | null>;
  recordStepOutcome(
    pathId: number,
    stepId: number,
    outcome: StepOutcomeRequest,
  ): Promise<StepOutcomeResponse>;
  getConceptMastery(domainKey?: string): Promise<ConceptMasteryResponse[]>;

  /* Public course catalog */
  listPublicCourses(opts?: { skip?: number; limit?: number }): Promise<PublicCourseRead[]>;
  listCoursesByDomain(domainKey: string, opts?: { skip?: number; limit?: number }): Promise<Course[]>;
  listCoursesByTrack(domainKey: string, trackKey: string, opts?: { skip?: number; limit?: number }): Promise<Course[]>;

  /* AI tutor */
  createConversation(
    title: string,
    courseId?: number | null,
  ): Promise<ConversationRead>;
  tutorAsk(
    conversationId: number,
    question: string,
    courseId?: number | null,
    lessonId?: number | null,
    mode?: string,
    trackKey?: string | null,
    featureId?: string | null,
    ideContext?: IDEContext | null,
  ): Promise<ChatMessage>;
  getAiStatus(): Promise<AiStatus>;

  /* Programming practice (TASK 07) */
  practiceStart(
    problemId: string,
    title: string,
    description: string,
    language?: string,
    difficulty?: string,
  ): Promise<{ success: boolean; attemptId?: number | null; error?: string | null }>;
  practiceSubmit(
    attemptId: number,
    code: string,
    language?: string,
  ): Promise<{
    success: boolean;
    error?: string | null;
    result?: string | null;
    feedbackText?: string | null;
    learningPoint?: string | null;
    nextStep?: string | null;
    isComplete?: boolean | null;
  }>;
  practiceHint(
    attemptId: number,
    hintLevel?: number,
  ): Promise<{ success: boolean; hint?: string | null; error?: string | null }>;

  /* Programming assessment (TASK 08) */
  assessmentStart(
    blueprintId: string,
    title: string,
    questions: Array<{ id?: string; title?: string; prompt?: string; language?: string; difficulty?: string; questionType?: string }>,
  ): Promise<{ success: boolean; attemptId?: number | null; error?: string | null }>;
  assessmentSubmit(
    attemptId: number,
    questionId: string,
    answerText?: string | null,
    code?: string | null,
    language?: string,
  ): Promise<{
    success: boolean;
    error?: string | null;
    result?: string | null;
    score?: number | null;
    feedback?: string | null;
    confidence?: string | null;
  }>;

  /* Voice (STT/TTS) */
  getVoiceStatus(): Promise<VoiceStatus>;

  /* Programming execution (TASK 15) */
  getExecutionCapabilities(): Promise<{
    languages: Array<{
      id: string;
      name: string;
      available: boolean;
      isExecutable: boolean;
      extensions: string[];
      entry_files: string[];
      compile_available: boolean;
      version_pinned_image: string | null;
      reason_unavailable: string | null;
    }>;
    sandbox_backend: string;
    sandbox_hardened: boolean;
    limitations: string[];
  }>;
  submitExecution(
    language: string,
    entryFile: string,
    files: Array<{ path: string; content: string }>,
    workspaceId?: string | null,
    idempotencyKey?: string | null,
  ): Promise<{
    executionId: string;
    status: string;
    message: string;
  }>;
  getExecution(executionId: string): Promise<{
    id: string;
    ownerId: number;
    language: string;
    entryFile: string;
    status: string;
    createdAt: string;
    startedAt: string | null;
    finishedAt: string | null;
    exitCode: number | null;
    stdout: string | null;
    stderr: string | null;
    diagnostics: Array<{
      id: string;
      filePath: string;
      line: number;
      column: number;
      endLine: number;
      endColumn: number;
      severity: string;
      code: string | null;
      message: string;
      source: string | null;
    }>;
    resourceUsage: {
      cpuSeconds: number | null;
      memoryMaxBytes: number | null;
      maxRssBytes: number | null;
    } | null;
    errorMessage: string | null;
  }>;
  getExecutionOutput(executionId: string): Promise<{
    executionId: string;
    stdout: string;
    stderr: string;
    exitCode: number | null;
    status: string;
  }>;
  getExecutionDiagnostics(executionId: string): Promise<Array<{
    id: string;
    filePath: string;
    line: number;
    column: number;
    endLine: number;
    endColumn: number;
    severity: string;
    code: string | null;
    message: string;
    source: string | null;
  }>>;
  cancelExecution(executionId: string): Promise<{
    executionId: string;
    status: string;
  }>;
}

export function makeAdaptiveLearningApi(
  apiFetch: (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>,
): AdaptiveLearningApi {
  return {
    async listDomains() {
      const res = await apiFetch("/api/domains");
      if (!res.ok) throw new Error("Could not load academic domains.");
      return json<DomainList>(res);
    },
    async getDomain(key: string) {
      const res = await apiFetch(`/api/domains/${encodeURIComponent(key)}`);
      if (!res.ok) throw new Error("Domain not found.");
      return json<DomainDetail>(res);
    },
    async getDomainSubjects(key: string) {
      const res = await apiFetch(
        `/api/domains/${encodeURIComponent(key)}/subjects`,
      );
      if (!res.ok) throw new Error("Could not load subjects.");
      return json<SubjectRead[]>(res);
    },
    async getDomainConcepts(key: string) {
      const res = await apiFetch(
        `/api/domains/${encodeURIComponent(key)}/concepts`,
      );
      if (!res.ok) throw new Error("Could not load concepts.");
      return json<ConceptRead[]>(res);
    },
    async listDomainTracks(domainKey: string) {
      const res = await apiFetch(
        `/api/domains/${encodeURIComponent(domainKey)}/tracks`,
      );
      if (!res.ok) throw new Error("Could not load tracks.");
      return json<TrackRead[]>(res);
    },
    async getDomainTrack(domainKey: string, trackKey: string) {
      const res = await apiFetch(
        `/api/domains/${encodeURIComponent(domainKey)}/tracks/${encodeURIComponent(trackKey)}`,
      );
      if (!res.ok) throw new Error("Track not found.");
      return json<TrackRead>(res);
    },
    async startDiagnostic(req) {
      const res = await apiFetch("/api/diagnostic/session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(req),
      });
      if (!res.ok) throw new Error("Could not start diagnostic session.");
      return json<DiagnosticNextResponse>(res);
    },
    async submitDiagnosticAnswer(sessionId, answer) {
      const res = await apiFetch(
        `/api/diagnostic/session/${sessionId}/answer`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(answer),
        },
      );
      if (!res.ok) throw new Error("Could not submit diagnostic answer.");
      return json<DiagnosticNextResponse>(res);
    },
    async getDiagnosticResult(sessionId) {
      const res = await apiFetch(
        `/api/diagnostic/session/${sessionId}/result`,
      );
      if (!res.ok) throw new Error("Could not load diagnostic result.");
      return json<DiagnosticResultResponse>(res);
    },
    async getLatestDiagnosticResult(domainKey) {
      const res = await apiFetch(
        `/api/diagnostic/result?domain_key=${encodeURIComponent(domainKey)}`,
      );
      if (!res.ok) throw new Error("No diagnostic result found.");
      return json<DiagnosticResultResponse>(res);
    },
    async generateLearningPath(req) {
      const res = await apiFetch("/api/learning-paths", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(req),
      });
      if (!res.ok) throw new Error("Could not generate learning path.");
      return json<LearningPathResponse>(res);
    },
    async getLearningPath(pathId) {
      const res = await apiFetch(`/api/learning-paths/${pathId}`);
      if (!res.ok) throw new Error("Could not load learning path.");
      return json<LearningPathResponse>(res);
    },
    async getNextStep(pathId) {
      const res = await apiFetch(
        `/api/learning-paths/${pathId}/next-step`,
      );
      if (!res.ok) return null;
      return json<PathStepResponse>(res);
    },
    async recordStepOutcome(pathId, stepId, outcome) {
      const res = await apiFetch(
        `/api/learning-paths/${pathId}/steps/${stepId}/outcome`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(outcome),
        },
      );
      if (!res.ok) throw new Error("Could not record step outcome.");
      return json<StepOutcomeResponse>(res);
    },
    async getConceptMastery(domainKey) {
      const url = domainKey
        ? `/api/learning-paths/concept-mastery?domain_key=${encodeURIComponent(domainKey)}`
        : "/api/learning-paths/concept-mastery";
      const res = await apiFetch(url);
      if (!res.ok) throw new Error("Could not load concept mastery.");
      return json<ConceptMasteryResponse[]>(res);
    },
    async listPublicCourses(opts) {
      const skip = opts?.skip ?? 0;
      const limit = opts?.limit ?? 500;
      const res = await apiFetch(`/api/courses/public?skip=${skip}&limit=${limit}`);
      if (!res.ok) throw new Error("Could not load public course catalog.");
      return json<PublicCourseRead[]>(res);
    },
    async listCoursesByDomain(domainKey, opts) {
      const skip = opts?.skip ?? 0;
      const limit = opts?.limit ?? 50;
      const res = await apiFetch(
        `/api/courses/domains/${encodeURIComponent(domainKey)}/courses?skip=${skip}&limit=${limit}`,
      );
      if (!res.ok) throw new Error("Could not load courses for this domain.");
      return json<Course[]>(res);
    },
    async listCoursesByTrack(domainKey, trackKey, opts) {
      const skip = opts?.skip ?? 0;
      const limit = opts?.limit ?? 50;
      const res = await apiFetch(
        `/api/courses/tracks/${encodeURIComponent(domainKey)}/${encodeURIComponent(trackKey)}/courses?skip=${skip}&limit=${limit}`,
      );
      if (!res.ok) throw new Error("Could not load courses for this track.");
      return json<Course[]>(res);
    },
    async createConversation(title, courseId) {
      const res = await apiFetch("/api/conversations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, course_id: courseId ?? null }),
      });
      if (!res.ok) throw new Error("Could not create a tutoring conversation.");
      return json<ConversationRead>(res);
    },
    async tutorAsk(conversationId, question, courseId, lessonId, mode = "standard", trackKey, featureId, ideContext = null) {
      const res = await apiFetch("/ai/tutor/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          conversation_id: conversationId,
          question,
          course_id: courseId ?? null,
          lesson_id: lessonId ?? null,
          mode,
          track_key: trackKey ?? null,
          feature_id: featureId ?? null,
          material_ids: [],
          ide_context: ideContext ?? null,
        }),
      });
      if (!res.ok) throw new Error("The tutor could not respond right now.");
      return json<ChatMessage>(res);
    },
    async getAiStatus() {
      const res = await apiFetch("/api/conversations/ai-status");
      if (!res.ok) return { configured: false, provider: null, model: null, message: "AI unavailable" };
      return json<AiStatus>(res);
    },
    async practiceStart(problemId, title, description, language = "python", difficulty = "beginner") {
      const res = await apiFetch("/ai/practice/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ problem_id: problemId, title, description, language, difficulty }),
      });
      if (!res.ok) throw new Error("Could not start practice attempt.");
      return res.json();
    },
    async practiceSubmit(attemptId, code, language = "python") {
      const res = await apiFetch("/ai/practice/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ attempt_id: attemptId, code, language }),
      });
      if (!res.ok) throw new Error("Could not submit practice code.");
      return res.json();
    },
    async practiceHint(attemptId, hintLevel = 1) {
      const res = await apiFetch("/ai/practice/hint", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ attempt_id: attemptId, hint_level: hintLevel }),
      });
      if (!res.ok) throw new Error("Could not get practice hint.");
      return res.json();
    },
    async assessmentStart(blueprintId, title, questions) {
      const res = await apiFetch("/ai/assessment/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ blueprint_id: blueprintId, title, questions }),
      });
      if (!res.ok) throw new Error("Could not start assessment.");
      return res.json();
    },
    async assessmentSubmit(attemptId, questionId, answerText = null, code = null, language = "python") {
      const res = await apiFetch("/ai/assessment/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ attempt_id: attemptId, question_id: questionId, answer_text: answerText, code, language }),
      });
      if (!res.ok) throw new Error("Could not submit assessment answer.");
      return res.json();
    },
    async getVoiceStatus() {
      const res = await apiFetch("/api/voice/status");
      if (!res.ok) return { stt: false, tts: false };
      return json<VoiceStatus>(res);
    },

    /* Programming execution (TASK 15) */
    async getExecutionCapabilities() {
      const res = await apiFetch("/api/executions/capabilities");
      if (!res.ok) throw new Error("Could not load execution capabilities.");
      return json(res);
    },
    async submitExecution(language, entryFile, files, workspaceId = null, idempotencyKey = null) {
      const res = await apiFetch("/api/executions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          language,
          entry_file: entryFile,
          files,
          workspace_id: workspaceId,
          idempotency_key: idempotencyKey,
        }),
      });
      if (!res.ok) throw new Error("Could not submit execution.");
      return json(res);
    },
    async getExecution(executionId) {
      const res = await apiFetch(`/api/executions/${encodeURIComponent(executionId)}`);
      if (!res.ok) throw new Error("Could not load execution status.");
      return json(res);
    },
    async getExecutionOutput(executionId) {
      const res = await apiFetch(
        `/api/executions/${encodeURIComponent(executionId)}/output`,
      );
      if (!res.ok) throw new Error("Could not load execution output.");
      return json(res);
    },
    async getExecutionDiagnostics(executionId) {
      const res = await apiFetch(
        `/api/executions/${encodeURIComponent(executionId)}/diagnostics`,
      );
      if (!res.ok) throw new Error("Could not load diagnostics.");
      return json(res);
    },
    async cancelExecution(executionId) {
      const res = await apiFetch(
        `/api/executions/${encodeURIComponent(executionId)}/cancel`,
        { method: "POST" },
      );
      if (!res.ok) throw new Error("Could not cancel execution.");
      return json(res);
    },
  };
}

import { useAuth } from "@/components/AuthContext";

export function useAdaptiveLearningApi(): AdaptiveLearningApi {
  const { apiFetch } = useAuth();
  return makeAdaptiveLearningApi(apiFetch);
}