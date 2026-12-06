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
  difficulty_level: string | null;
  estimated_hours: number | null;
  prerequisites: string | null;
  learning_outcomes: string | null;
  teaching_format: string | null;
  resources: string | null;
  is_archived: boolean;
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

export interface ChatMessage {
  id: number | string;
  role: "user" | "assistant";
  content: string;
  conversation_id: number;
  sources?: Array<{ document_title: string; section?: string; page?: number; slide?: number }>;
  evidence_type?: string;
}

export interface Material {
  id: number;
  original_filename: string;
  content_type: string;
  file_size_bytes: number;
  status: string;
  created_at: string;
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

export interface Topic {
  id: number;
  title: string;
  description: string | null;
  order_index: number;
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
