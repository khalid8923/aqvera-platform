export interface Course {
  id: number;
  title: string;
  university: string | null;
  department: string | null;
  course_code: string | null;
  semester: string | null;
  description: string | null;
  primary_language: string;
  subject_domain: string | null;
  track_id: number | null;
  domain_key: string | null;
  difficulty_level: string | null;
  estimated_hours: number | null;
  prerequisites: string | null;
  learning_outcomes: string | null;
  teaching_format: string | null;
  resources: string | null;
  is_archived: boolean;
  is_published: boolean;
  owner_id?: number;
  created_at: string;
  updated_at: string;
}

export interface Conversation {
  id: number;
  title: string;
  course_id: number | null;
  owner_id?: number;
  created_at?: string;
  updated_at: string;
  messages?: ChatMessage[];
}

export interface Material {
  id: number;
  original_filename: string;
  content_type: string;
  file_size_bytes: number;
  status: string;
  created_at: string;
}

export interface Attachment {
  id: string;
  material_id?: number;
  original_filename: string;
  content_type: string;
  file_size_bytes: number;
  status: "uploading" | "uploaded" | "failed";
  preview_url?: string | null;
  error?: string | null;
}

export type MessageStatus = "sending" | "sending_error" | "stopped" | "complete";

export interface ChatMessageSource {
  document_id?: string;
  document_title: string;
  section?: string | null;
  page?: number | null;
  slide?: number | null;
  evidence_id?: number | null;
  chunk_id?: number | null;
  source_key?: string | null;
  version_id?: number | null;
  url?: string | null;
  license_name?: string | null;
  verification_status?: string | null;
  citation_id?: string | null;
}

export interface ChatMessage {
  id: number | string;
  role: "user" | "assistant";
  content: string;
  conversation_id: number;
  sources?: ChatMessageSource[];
  evidence_type?: string;
  provider?: string | null;
  model?: string | null;
  status?: MessageStatus;
  attachments?: Attachment[];
  tool_result_id?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface Note {
  id: number;
  title: string;
  content: string;
  course_id: number | null;
  topic_id: number | null;
  notebook_id: number | null;
  is_pinned: boolean;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
}

export interface FlashcardDeck {
  id: number;
  title: string;
  description: string | null;
  course_id: number | null;
  topic_id: number | null;
  is_ai_generated: boolean;
  created_at: string;
  updated_at: string;
}

export interface Flashcard {
  id: number;
  deck_id: number;
  front: string;
  back: string;
  interval: number;
  repeat_count: number;
  ease_factor: number;
  next_review_at: string | null;
  last_reviewed_at: string | null;
  lapses: number;
}

export interface Assessment {
  id: number;
  title: string;
  description: string | null;
  course_id: number | null;
  topic_id: number | null;
  time_limit_minutes: number | null;
  is_mock_exam: boolean;
  is_ai_generated: boolean;
  created_at: string;
}

export interface TopicMastery {
  id: number;
  topic_id: number;
  estimated_mastery: number;
  confidence: number;
  evidence_count: number;
  last_interaction_at: string | null;
}

export interface StudyRecommendation {
  id: number;
  user_id: number;
  course_id: number | null;
  topic_id: number | null;
  type: string;
  reason: string;
  evidence: string | null;
  priority: string | null;
  suggested_action: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface Topic {
  id: number;
  title: string;
  description: string | null;
  order_index: number;
  module_id?: number | null;
}

export interface Module {
  id: number;
  course_id: number;
  title: string;
  description: string | null;
  order_index: number;
  estimated_hours: number | null;
  created_at: string;
  updated_at: string;
  topics?: Topic[];
}

export interface Lesson {
  id: number;
  topic_id: number;
  title: string;
  content: string | null;
  content_type: string;
  order_index: number;
  estimated_minutes: number | null;
  is_published: boolean;
  created_at: string;
  updated_at: string;
}

export interface Enrollment {
  id: number;
  user_id: number;
  course_id: number;
  status: string;
  enrolled_at: string;
  completed_at: string | null;
  last_lesson_id: number | null;
  last_accessed_at: string | null;
  course?: Course | null;
}

export interface LessonProgressSummary {
  lesson_id: number;
  title: string;
  order_index: number;
  status: string; // not_started | in_progress | completed
  completed_at: string | null;
  estimated_minutes: number | null;
}

export interface CourseProgress {
  course_id: number;
  title: string;
  status: string; // active | completed | not_enrolled
  total_lessons: number;
  completed_lessons: number;
  remaining_lessons: number;
  percent_complete: number;
  last_lesson_id: number | null;
  last_accessed_at: string | null;
  lessons: LessonProgressSummary[];
}

/* ============================================================
   Specialized educational tools (ten academic domains)
   ============================================================ */

export type ToolDomain =
  | "programming"
  | "statistics"
  | "mathematics"
  | "physics"
  | "chemistry"
  | "biology"
  | "engineering"
  | "economics"
  | "earth_sciences"
  | "linguistics";

export type ToolLevel = "core" | "advanced" | "expert";

export type ToolFieldType =
  | "code"
  | "text"
  | "textarea"
  | "number"
  | "select"
  | "multiselect"
  | "boolean"
  | "dataset"
  | "sql"
  | "json";

export interface ToolField {
  name: string;
  label: string;
  type: ToolFieldType;
  required?: boolean;
  placeholder?: string;
  options?: Array<{ value: string; label: string }>;
  default?: string | number | boolean | string[] | null;
  min?: number;
  max?: number;
  step?: number;
  rows?: number;
  description?: string;
}

export interface ToolCapability {
  id: string;
  name: string;
  description: string;
  domain: ToolDomain;
  category: string;
  difficulty: ToolLevel;
  fields: ToolField[];
  available: boolean;
  unavailable_reason?: string | null;
  has_visualization: boolean;
  supports_save: boolean;
  requires_sandbox?: boolean;
}

export interface ToolResult {
  id: string;
  tool_id: string;
  conversation_id: number;
  user_id?: number;
  input: Record<string, unknown> | null;
  output: Record<string, unknown> | null;
  status: "success" | "error" | "unavailable";
  error_message?: string | null;
  visualization_data?: Record<string, unknown> | null;
  created_at: string;
  updated_at?: string;
}

export interface ToolTable {
  columns?: Array<string | number>;
  rows?: Array<Array<unknown>>;
}

export interface ToolOutput {
  summary?: string;
  formula?: string | null;
  steps?: string[];
  table?: ToolTable | null;
  data?: Record<string, unknown>;
  assumptions?: string[];
  warnings?: string[];
  visualization?: Record<string, unknown> | null;
}

export interface ToolCatalogResponse {
  tools: ToolCapability[];
  domains: Array<{ id: ToolDomain; label: string }>;
  levels: ToolLevel[];
  categories: Array<{ domain: string; category: string; label: string; count: number }>;
}

export interface ToolExecuteRequest {
  tool_id: string;
  input: Record<string, unknown>;
  conversation_id?: number | null;
}

export interface ToolExecuteResponse {
  result_id: string;
  tool_id: string;
  status: "success" | "error" | "unavailable";
  output: ToolOutput;
  error_message?: string | null;
  visualization_data?: Record<string, unknown> | null;
  available: boolean;
  unavailable_reason?: string | null;
  execution_time_ms?: number;
  persisted: boolean;
}

export interface ToolResultRead {
  id: string;
  tool_id: string;
  conversation_id: number;
  input: Record<string, unknown> | null;
  output: ToolOutput | null;
  status: "success" | "error" | "unavailable";
  error_message?: string | null;
  visualization_data?: Record<string, unknown> | null;
  created_at: string;
}

/* ============================================================
   Content Studio
   ============================================================ */

export interface LessonVersion {
  id: number;
  lesson_id: number;
  version_label: string;
  title: string;
  content: string | null;
  content_type: string;
  order_index: number;
  estimated_minutes: number | null;
  state: string; // draft | review | approved | published | archived
  is_ai_generated: boolean;
  ai_provider: string | null;
  ai_model: string | null;
  generated_draft_id: number | null;
  change_summary: string | null;
  created_by: number | null;
  created_at: string;
  published_at: string | null;
}

export interface LearningObjective {
  id: number;
  course_id: number;
  lesson_id: number | null;
  code: string;
  statement: string;
  bloom_level: string | null;
  difficulty: string | null;
  order_index: number;
  is_core: boolean;
}

export interface LessonPrerequisite {
  id: number;
  course_id: number;
  lesson_id: number;
  prerequisite_lesson_id: number;
  requirement_type: string; // required | recommended
}

export interface ContentGenerationDraft {
  id: number;
  course_id: number;
  lesson_id: number | null;
  generated_by_user_id: number;
  provider: string;
  model: string | null;
  content_type: string;
  title: string;
  content: string;
  rationale: string | null;
  source_refs: unknown[] | null;
  status: string; // pending_review | approved | rejected | superseded
  reviewed_by: number | null;
  reviewed_at: string | null;
  review_note: string | null;
  promoted_version_id: number | null;
  estimated_cost_usd: number;
  created_at: string;
}

export interface ContentValidationRecord {
  id: number;
  course_id: number;
  lesson_id: number | null;
  lesson_version_id: number | null;
  validated_by_user_id: number | null;
  validation_type: string;
  passed: boolean;
  score: number | null;
  checks: unknown[] | null;
  findings: string | null;
  created_at: string;
}

export interface VisualContent {
  id: number;
  course_id: number;
  lesson_id: number;
  objective_id: number | null;
  kind: string; // diagram | chart | concept_map | process | code_example | interactive_spec
  title: string;
  spec: Record<string, unknown>;
  alt_text: string | null;
  render_hints: Record<string, unknown> | null;
  created_by: number | null;
  created_at: string;
  updated_at: string;
}

export interface ContentReview {
  id: number;
  course_id: number;
  lesson_id: number | null;
  lesson_version_id: number | null;
  generation_draft_id: number | null;
  reviewed_by: number;
  decision: string; // approved | rejected | changes_requested
  note: string | null;
  reviewed_at: string;
}

/* --- Track / Specialization types --- */

export interface TrackRead {
  id: number;
  domain_id: number;
  key: string;
  label: string;
  description: string | null;
  order_index: number;
  is_active: boolean;
  status: string;
  difficulty_level: string | null;
  estimated_hours: number | null;
  created_at: string;
  updated_at: string;
}

export interface DomainWithTracks {
  key: string;
  label: string;
  description: string | null;
  is_active: boolean;
  order_index: number;
  tracks: TrackRead[];
  verified_sources: number;
  ingested_sources: number;
  total_chunks: number;
  total_concepts: number;
  is_complete: boolean;
}
