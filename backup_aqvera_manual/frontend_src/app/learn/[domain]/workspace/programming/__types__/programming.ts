// Programming module types.
// These types are internal to the Programming module and mirror
// the backend contracts in backend/app/tools/domains/programming/contracts.py.
// They do not duplicate Shared Core API types.

export interface ProgrammingFeatureReference {
  feature_id: string; // PRG-01 through PRG-44
  name: string;
  enabled: boolean;
  requires_sandbox: boolean;
}

export interface ProgrammingModuleConfig {
  domain_key: string;
  features: Record<string, ProgrammingFeatureReference>;
}

export interface ProgrammingAIContext {
  domain_key: string;
  track_key: string | null;
  course_id: number | null;
  lesson_id: number | null;
  topic: string | null;
  learning_objective: string | null;
  student_level: "beginner" | "intermediate" | "advanced";
  question: string;
  code_snippet: string | null;
  execution_output: string | null;
  feature_id: string; // PRG-01 through PRG-44
  mode:
    | "explain"
    | "step_by_step"
    | "simplify"
    | "examples"
    | "socratic"
    | "review"
    | "problem"
    | "misconception"
    | "summary"
    | "practice";
  language: string;
}

export interface ProgrammingTrack {
  key: string;
  label: string;
  description: string | null;
  difficulty_level: string | null;
  estimated_hours: number | null;
}

export interface ProgrammingManifest {
  domain_key: string;
  domain_label: string;
  domain_slug: string;
  description: string;
  module_version: string;
  levels: string[];
  tracks: ProgrammingTrack[];
  feature_ids: string[];
  content_available: boolean;
  is_complete: boolean;
}
