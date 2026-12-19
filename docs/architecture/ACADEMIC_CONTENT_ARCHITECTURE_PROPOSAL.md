# AQVERA — Academic Content Architecture Proposal

`docs/architecture/ACADEMIC_CONTENT_ARCHITECTURE_PROPOSAL.md`

**Branch:** `release/15-user-launch`  
**Status:** Architecture proposal only — no application code, database, API, or UI changes made.  
**Decision-marking convention:** Every architectural decision is marked `DECIDED` (confirmed by existing project constraints), `PROPOSED` (recommended, not approved), `OPEN` (requires further investigation), or `DEFERRED` (intentionally postponed), consistent with `AGENTS.md` and `DECISION_LOG.md`.

---

## 1. Executive Summary

AQVERA is an AI-powered adaptive academic learning platform (modular monolith: FastAPI backend, Next.js frontend, `ai/` subsystem, SQLite dev / PostgreSQL target). The core student journey (auth, courses, materials, notes, flashcards, assessments, topic mastery) is implemented and tested. What is missing is a **curated, versioned, domain-structured academic content layer** — a single source of truth for the domains, tracks, courses, modules, topics, lessons, objectives, concepts, assessments, and academic sources that AQVERA teaches.

This document audits the existing academic content architecture, identifies duplication and inconsistency, and proposes a clean, scalable academic content hierarchy plus a dedicated `academic-content/` file-based content directory. It is a **design artifact only**. It does not implement, migrate, or reorganize anything, and it does not touch backend models, API contracts, frontend components, or database data.

The central recommendation:

- Introduce one consistent 10-level academic hierarchy: Domain → Track/Specialization → Course → Module → Topic → Lesson → Learning Objective → Concept/Skill → Assessment → Academic Source/Reference.
- Store curated platform content as authored files under a new root directory `academic-content/` (`domains/`, `catalog/`), using YAML for metadata and Markdown for narrative content.
- Keep the `AcademicSource` registry (`backend/app/models/academic.py`) as the authoritative source for verified academic references and source traceability.
- Keep existing user-owned courses, student progress, enrollments, and assessment history untouched and safe.
- Define a staged, incremental migration path that never deletes legacy code until its replacement is verified.

---

## 2. Existing Architecture Audit

This section records what currently exists, with actual repository paths as evidence. Nothing here is a recommendation; all observations describe the current state.

### 2.1 Documents reviewed

| Document | Path | Relevance |
|---|---|---|
| AGENTS.md | `AGENTS.md` | Agent workflow rules, DECIDED/PROPOSED/OPEN/DEFERRED marking |
| PROJECT_CONTEXT.md | `PROJECT_CONTEXT.md` | Repo state, constraints, phase snapshot |
| README.md | `README.md` | Implementation status, tech stack, DB schema summary, honest feature matrix |
| SYSTEM_ARCHITECTURE.md | `docs/architecture/SYSTEM_ARCHITECTURE.md` | Module boundaries, dependency direction, DB tables, data flows |
| DOMAIN_BOUNDARIES.md | `docs/architecture/DOMAIN_BOUNDARIES.md` | 9-domain logical decomposition (Academic Structure domain owns courses/modules/lessons/topics/objectives/prerequisites) |
| CONTENT_KNOWLEDGE_ARCHITECTURE.md | `docs/architecture/CONTENT_KNOWLEDGE_ARCHITECTURE.md` | Content pipeline, source traceability, derived vs. authoritative content |
| DATABASE_DESIGN.md | `docs/architecture/DATABASE_DESIGN.md` | Full ERD and entity definitions (courses/modules/lessons/topics/objectives, academic_sources, lesson_versions, etc.) |
| DOMAIN_TEACHING_PROFILES.md | `docs/academic/DOMAIN_TEACHING_PROFILES.md` | Domain teaching profiles; Mathematics proposed, CS/Physics/Languages/Humanities deferred |
| STANDARD_TEACHING_METHODOLOGY.md | `docs/academic/STANDARD_TEACHING_METHODOLOGY.md` | Versioned teaching methodology, output contracts, validation rules, AI boundaries |
| CONTENT_QUALITY_STANDARD.md | `docs/product/CONTENT_QUALITY_STANDARD.md` | `ContentValidationRecord` layer, deterministic checks, citation `[source_key]` integrity, review/approval workflow |
| PRODUCT_REQUIREMENTS.md | `docs/product/PRODUCT_REQUIREMENTS.md` | FR-1..FR-26 including academic structure, teaching methodology, learner model, adaptive engine, assessment types |
| MVP_SCOPE.md | `docs/product/MVP_SCOPE.md` | Phases A–F; initial domain Mathematics proposed; out-of-scope items |
| AQVERA_UX_BLUEPRINT.md | `docs/product/AQVERA_UX_BLUEPRINT.md` | Information architecture, routes (`/discover`, `/catalog`, `/sections/[id]`, `/courses/[id]`, `/learn/[domain]`), user journeys, responsive breakpoints |
| design-system MASTER.md | `design-system/aqvera/MASTER.md` | Approved design tokens (ink/navy/baby-blue/orange), typography (Inter/Crimson Text), spacing, radii, borders, interaction states, RTL |
| FEATURE_REGISTRY.md | `artifacts/full-transformation/FEATURE_REGISTRY.md` | Per-feature status: DOM-01..DOM-22 all "UI ONLY"; DOM summary 0 working |

### 2.2 Backend implementation inspected

**Models (`backend/app/models/`):**
- `course.py` — `User`, `Course`, `Lesson`, `Enrollment`, `LessonProgress`, `Module`. Hierarchy: `Course` ← `Module` ← `Topic` (defined in `study.py`) ← `Lesson`. `Course.subject_domain` is a free-text `String(100)`; there is **no** `Domain`, `Track`, or `Specialization` table, and no foreign key from `Course` to an academic domain.
- `study.py` — `Note`, `Notebook`, `Tag`, `Topic`, `FlashcardDeck`, `Flashcard`, `FlashcardReview`, `Assessment`, `AssessmentQuestion`, `AssessmentAttempt`, `AssessmentAnswer`, `TopicMastery`. `Topic` links to `Course` and optionally `Module`; `Lesson` links to `Topic`; `Assessment` links to `Course` and optionally `Topic`.
- `adaptive_learning.py` — `AcademicDomain`, `Subject`, `Concept`, `ConceptPrerequisite` (domain → subject → concept prerequisite graph), plus `DiagnosticSession/Question/Answer/Result`, `LearningPath/Step/Revision`, `StudentConceptMastery`. This is the **only** place a formal `AcademicDomain`/`Subject`/`Concept` domain model exists. It is additive to `Course`/`Module`/`Topic`/`Lesson`; the two hierarchies are not joined.
- `content.py` (Content Studio) — `LessonVersion` (states: draft | review | approved | published | archived), `LearningObjective` (code, statement, bloom_level, difficulty, order_index, core flag), `LessonPrerequisite`, `ContentGenerationDraft`, `ContentValidationRecord`, `VisualContent`, `ContentReview`. Additive to `Lesson`; no existing columns modified.
- `academic.py` — `AcademicSource` (source_key, title, authors, domain, topics, language, source_type, license fields, `ingestion_status`, `verification_status`), `AcademicSourceVersion`, `SourcePage`, `SourceChunk` (with `embedding`, `embedding_model`), `SourceEvidence`, `CourseSourceLink` (bridges course/lesson/topic/module to an `AcademicSource`), `AIUsageEvent`.
- `auth.py`, `chat.py`, `material.py`, `media.py`, `message.py`, `student.py`, `tool.py`, `base.py`.

**Services (`backend/app/services/`):**
- `domain_service.py` — `_DOMAIN_SEEDS` (21 domain seeds with `key`/`label`/`description`), `seed_domain_catalog()`, `domain_coverage()` (honest coverage from verified sources + authored concepts), `get_domain()`, `list_subjects()`, `list_concepts()`, `concept_prerequisite_map()`.
- `academic_registry.py` — `ACADEMIC_DOMAINS` (12 domains), `DOMAIN_LABELS`, `_SOURCE_SEEDS` (~20 academic source seeds), `seed_registry()`, `VERIFIED`/`NEEDS_VERIFICATION`/`REJECTED`, `INGESTED`/`PARTIAL`/etc., `mark_verified()` (only after confirmed origin), `registry_summary()`.
- `course.py`, `study.py`, `content.py`, `adaptive.py`, `adaptive_teaching.py`, `academic_evidence.py`, `academic_grounding.py`, `academic_ingestion.py`, `academic_retrieval.py`, `material.py`, `material_processing.py`, `processing_worker.py`, `retrieval.py`, `storage.py`, `student_context.py`, `student_preferences.py`, `tools.py`, `diagnostic_service.py`, `learning_path_service.py`, `evaluation.py`, `ai_accounting.py`, `ai_cache.py`, `ai_runtime.py`, `auth.py`, `chat.py`, `email.py`, `demo_session.py`.

**API (`backend/app/api/`):**
- `domains.py` — `GET /domains` (catalog + coverage), `GET /domains/{key}`, `GET /domains/{key}/subjects`, `GET /domains/{key}/concepts`. Calls `domain_service.seed_domain_catalog()` on every request (idempotent; existing rows never overwritten).
- `courses.py` — `GET/POST/PATCH/DELETE /courses`, `GET/POST /courses/enrollments`, `GET /courses/public`, `POST /courses/{id}/publish|unpublish`, `GET/POST/PATCH/DELETE /courses/{id}/lessons`, `GET/POST/PATCH/DELETE /courses/{id}/modules`, `POST /courses/{id}/modules/reorder`, lesson completion, course progress.
- `academic.py`, `adaptive.py`, `admin_content.py`, `agent.py`, `auth.py`, `chat.py`, `content.py`, `diagnostic.py`, `learning_paths.py`, `materials.py`, `media.py`, `providers.py`, `student.py`, `study.py`, `tools.py`, `tutor.py`, `voice.py`.

**Tools (`backend/app/tools/`):**
- `tools/domains/` — 11 domain tool modules: `ai_systems.py`, `biology.py`, `chemistry.py`, `earth_sciences.py`, `economics.py`, `engineering.py`, `linguistics.py`, `mathematics.py`, `physics.py`, `programming.py`, `statistics.py`. Plus `registry.py`, `helpers.py`, `sandbox.py`, `types.py`. Per `DECISION_LOG.md` DT-1, 240 deterministic tools (40 per domain; 20 Core / 10 Advanced / 10 Expert) with namespaced IDs.
- `migrations/versions/` — 19 Alembic migrations, including `a1b2c3d4e5f6_add_universal_adaptive_learning.py` (AcademicDomain/Subject/Concept), `50265a751c02_add_content_studio_models.py`, `c3a7f9e2b1d4_publish_flag_on_courses.py`, `a3f7d1e2c4b6_add_learning_journey_models.py`, `f6a7b8c9d0e1_academic_knowledge.py`.

### 2.3 Frontend implementation inspected

**Lib (`frontend/src/lib/`):**
- `sections.ts` — `ACADEMIC_SECTIONS` (22 entries, each with `id`, `label`, `domain`, `description`), `SECTION_TOPICS` (topic labels per section id), `getSectionById()`, `getSectionByDomain()`, `getSectionTopics()`. This is the frontend's domain catalog.
- `types.ts` — `Course`, `Module`, `Topic`, `Lesson`, `Enrollment`, `CourseProgress`, `Assessment`, `TopicMastery`, `LearningObjective`, `LessonPrerequisite`, `ContentGenerationDraft`, `ContentValidationRecord`, `ContentReview`, `VisualContent`, `LessonVersion`, `ChatMessageSource`, `ToolDomain` (10 values: programming, statistics, mathematics, physics, chemistry, biology, engineering, economics, earth_sciences, linguistics), `ToolCapability`, `ToolCatalogResponse`.
- `api.ts` — `makeAdaptiveLearningApi()` with `listDomains()`, `getDomain(key)`, `getDomainSubjects(key)`, `getDomainConcepts(key)`, diagnostic, learning-path, concept-mastery, `listPublicCourses()`, tutor, voice. Backend routes called via `/api/*` Next.js rewrite.

**Pages (`frontend/src/app/`):**
- `discover/page.tsx` — Domain discovery cards + published course list + search + domain/difficulty/status filters. Consumes `api.listDomains()` and `api.listPublicCourses()`.
- `learn/[domain]/page.tsx` — Domain landing: `EduDomainHeader`, `EduDomainNavigation`, diagnostic start, "Courses in {domain.label}" section (`EduCourseGrid`/`EduCourseCard`). Status computed from `domain.is_complete` / `total_concepts` / `verified_sources`.
- `courses/page.tsx`, `courses/[id]/page.tsx` — Course library and course workspace.
- `catalog/page.tsx` — Public course catalog.

**Components (`frontend/src/components/`):**
- `EduDomainHeader.tsx`, `EduDomainNavigation.tsx`, `EduCourseCard.tsx`, `EduCourseCurriculum.tsx`, `DiscoveryCards.tsx` (used by discover page), `EduCourseDetailsHeader.tsx`, `EduCourseFilters.tsx`, `EduEmptyState.tsx`, `EduLessonNavigation.tsx`, `EduModuleAccordion.tsx`, `EduLearningProgress.tsx`, plus domain-specific studios (`DeveloperStudio.tsx`, `MathNotebook.tsx`, `ExperimentalPhysicsLab.tsx`, `MolecularLaboratory.tsx`, `DataAnalyticsStudio.tsx`, `BioDiscoveryStudio.tsx`, `EngineeringBlueprint.tsx`, `AISystemsStudio.tsx`).

### 2.4 Existing academic systems — where things are defined

| Concern | Where defined | Operational? |
|---|---|---|
| Academic domains (frontend catalog) | `frontend/src/lib/sections.ts` `ACADEMIC_SECTIONS` | UI-only catalog; drives `/discover` and `/learn/[domain]` |
| Academic domains (backend catalog) | `backend/app/services/domain_service.py` `_DOMAIN_SEEDS` + `AcademicDomain` table | Seeded into DB on request; coverage reported honestly |
| Academic domains (source registry) | `backend/app/services/academic_registry.py` `ACADEMIC_DOMAINS` | 12 domains; used for `AcademicSource.domain` grouping |
| Domain tools | `backend/app/tools/domains/*.py` | 11 domain modules; 240 deterministic tools (DECISION_LOG DT-1) |
| Subjects | `backend/app/models/adaptive_learning.py` `Subject` | DB table; no evidence of seed data |
| Concepts / skills | `backend/app/models/adaptive_learning.py` `Concept` + `ConceptPrerequisite` | DB table; prerequisite graph; no evidence of seed data |
| Tracks / specializations | **Nowhere** — no `Track` or `Specialization` entity exists in DB, API, schemas, or frontend | Not implemented |
| Courses | `backend/app/models/course.py` `Course`; API `backend/app/api/courses.py`; frontend types `types.ts` `Course` | Operational (full CRUD, publish/unpublish, public catalog) |
| Modules | `backend/app/models/course.py` `Module`; API `courses.py` | Operational |
| Topics | `backend/app/models/study.py` `Topic` | Operational |
| Lessons | `backend/app/models/course.py` `Lesson`; Content Studio `LessonVersion` | Operational (basic); versioning/review via Content Studio |
| Learning objectives | `backend/app/models/content.py` `LearningObjective`; `adaptive_learning.py` `Concept.description` doubles as objective statement | Operational (Content Studio); two parallel representations |
| Assessments | `backend/app/models/study.py` `Assessment`/`AssessmentQuestion`/`AssessmentAttempt`/`AssessmentAnswer` | Operational (MCQ/T/F/short/essay, deterministic grading) |
| Academic sources / references | `backend/app/models/academic.py` `AcademicSource`…`SourceChunk`, `CourseSourceLink`; service `academic_registry.py` | Operational (registry + ingestion); only 1 source verified (`crowell-mechanics`) |
| Content versions & publishing approval | `backend/app/models/content.py` `LessonVersion`, `ContentReview`, `ContentValidationRecord`, `ContentGenerationDraft` | Operational (draft/review/approved/published/archived workflow) |

### 2.5 What is operational vs. planned

Per `README.md` "Honest Implementation Status" and `FEATURE_REGISTRY.md`:

- **Operational:** course CRUD, publish/unpublish, public catalog, modules, topics, lessons, assessments (deterministic grading), topic mastery, notes, flashcards (SM-2), material upload/processing, AI tutor (mock provider; honest `not_configured` without a key), academic source registry (listing + verification workflow), Content Studio versioning/review/validation.
- **Partially operational:** domain catalog (seeded but coverage is honest — most domains lack verified sources and authored concepts), frontend search UIs (backend exists, frontend UI not built), citation rendering (backend + partial UI), adaptive teaching (Standard mode functional; Pro Max requires eligible model).
- **Planned / not implemented:** all 22 academic domains are "UI ONLY" (FEATURE_REGISTRY DOM summary); semantic/vector retrieval; AI content generation with academic review; multimodal teaching; PostgreSQL/Redis/S3 production stack.

---

## 3. Identified Problems

### 3.1 Duplicate domain definitions (critical)

Four independent, out-of-sync domain catalogs exist with no single source of truth:

1. `frontend/src/lib/sections.ts` — `ACADEMIC_SECTIONS`: 22 entries, fields `id`/`label`/`domain`/`description`.
2. `backend/app/services/domain_service.py` — `_DOMAIN_SEEDS`: 21 entries, fields `key`/`label`/`description`, persisted to `academic_domains` table.
3. `backend/app/services/academic_registry.py` — `ACADEMIC_DOMAINS` / `DOMAIN_LABELS`: 12 domains, used only to group `AcademicSource` rows.
4. `frontend/src/lib/types.ts` — `ToolDomain` union: 10 values used for the deterministic tool catalog.

Plus `FEATURE_REGISTRY.md` DOM-01..DOM-22 (22 domains) and `backend/app/tools/domains/` (11 domain modules).

**Inconsistent identifiers across catalogs:**

| Frontend `sections.ts` `domain` | Backend `domain_service.py` `key` | Backend `academic_registry.py` | Frontend `types.ts` `ToolDomain` | Notes |
|---|---|---|---|---|
| `natural-sciences` (id) / `natural_sciences` (domain) | — | — | — | Inconsistent within one file |
| `statistics` | `probability_statistics` | `probability_statistics` | `statistics` | Key mismatch |
| `physics` | `physics` | `physics` | `physics` | Consistent |
| `chemistry` | `chemistry` | `chemistry` | `chemistry` | Consistent |
| `biology` | `biology` | `biology` | `biology` | Consistent |
| `engineering` | `engineering` | `engineering` | `engineering` | Consistent |
| `programming` | `programming` | `programming` | `programming` | Consistent |
| `mathematics` | `mathematics` | `mathematics` | `mathematics` | Consistent |
| `humanities` | `philosophy` | — | — | No direct mapping |
| `languages` | `linguistics_language_sciences` | `linguistics_language_sciences` | `linguistics` | Key mismatch |
| `medicine` | `medicine` | — | — | Not in registry |
| `history` | `history` | — | — | Not in registry |
| `geography` | `geography` | `earth_environmental_sciences` | `earth_sciences` | Key/label mismatch |
| `economics` | `economics_business_finance` | `economics_business_finance` | `economics` | Key mismatch |
| `business` | `economics_business_finance` | `economics_business_finance` | — | Collapsed differently |
| `accounting` | — | — | — | Frontend only |
| `sports-science` | — | — | — | Frontend only |
| `literature` | — | — | — | Frontend only |
| `philosophy` | `philosophy` | — | — | |
| `psychology` | `psychology` | — | — | |
| `sociology` | `sociology` | — | — | |
| `political-science` | `political_science` | — | — | Key mismatch |
| `arabic-language` | — | — | — | |
| `english-language` | — | — | — | |
| `other-languages` | — | — | — | |
| `ai_systems` | `ai_systems` | `ai_systems` | — | Backend only |
| `law` | `law` | — | — | Backend seed only |
| `nursing` | `nursing` | — | — | Backend seed only |
| `astronomy` | `astronomy` | — | — | Backend seed only |
| `music` | `music` | — | — | Backend seed only |

### 3.2 No Track / Specialization entity

The proposed hierarchy requires Track/Specialization as a distinct level between Domain and Course. The current model has no such entity: `Course` links only to a free-text `subject_domain` string (`backend/app/models/course.py:36`). Tracks/specializations are not represented in DB, API, schemas, or frontend.

### 3.3 Two parallel academic hierarchies not joined

Hierarchy A (user-owned courses): `courses → modules → topics → lessons` (`backend/app/models/course.py`, `study.py`).
Hierarchy B (adaptive domain knowledge): `academic_domains → subjects → concepts → concept_prerequisites` (`backend/app/models/adaptive_learning.py`).
They are not connected: `LearningPathStep` references `concept_id`, `subject_id`, `objective_id`, `lesson_id` loosely, but there is no formal mapping from a `Course`/`Module`/`Topic`/`Lesson` to a `Subject`/`Concept`. This means curated course content and the adaptive concept graph evolve independently.

### 3.4 Two parallel learning-objective representations

- `backend/app/models/content.py:LearningObjective` (course/lesson-scoped, `code`, `statement`, `bloom_level`, `difficulty`, `is_core`) — Content Studio.
- `backend/app/models/adaptive_learning.py:Concept` (subject-scoped, `description` as objective statement, `difficulty_level`) — adaptive engine.
Plus `frontend/src/lib/types.ts:LearningObjective` mirrors the Content Studio shape. No single source of truth for an objective's identity across course authoring and adaptive sequencing.

### 3.5 Domain coverage is honest but empty

`domain_service.domain_coverage()` marks a domain `is_complete` only when it has ≥1 verified + ingested source with chunks AND authored concepts. Per `FEATURE_REGISTRY.md` and `DECISION_LOG.md` (UA-7), only `crowell-mechanics` (Physics) is verified+ingested, and it is a 1-page/1-chunk test seed. All other sources are `NEEDS_VERIFICATION` / `not_ingested`. Therefore **no domain is operationally complete**; all 22 are "UI ONLY" (FEATURE_REGISTRY DOM summary). The discovery UI correctly shows "not enough content yet" for most domains.

### 3.6 Course domain is an untyped free-text string

`Course.subject_domain` (`backend/app/models/course.py:36`) is a nullable `String(100)` with no foreign key, no enumeration, and no validation tying it to any domain catalog. Frontend filters courses by `c.subject_domain === domainFilter` (`discover/page.tsx:125`), which silently breaks when keys differ between frontend (`sections.ts`) and backend (`domain_service.py`).

### 3.7 No file-based curated content source

All academic content currently lives only in the database (user-owned courses) or in the academic source registry (external references). There is no `academic-content/` directory, no authored `course.yaml`/domain/track metadata, and no published pipeline from authored files to consumable platform content. Curated platform courses cannot be distinguished from student-owned courses at the source level.

### 3.8 Inconsistent primary-key convention

`DATABASE_DESIGN.md` states all tables use UUID primary keys, but `backend/app/models/` uses `Integer` primary keys (`id: Mapped[int]`). This is a documentation/implementation divergence noted for awareness; it is outside this proposal's scope to change.

---

## 4. Proposed Academic Hierarchy

One consistent 10-level hierarchy. Each level has a single responsibility and a single parent (except Concept/Skill, which may be referenced by multiple lessons/objectives through a prerequisite graph).

| # | Entity | Responsibility | Parent | Child |
|---|---|---|---|---|
| 1 | **Academic Domain** | Broad field of study (e.g. Programming, Mathematics, Physics). Owns the domain catalog entry, coverage status, and the set of tracks. | — | Track |
| 2 | **Track / Specialization** | A coherent program of study within a domain (e.g. "Web Frontend Development" within Programming). Owns the ordered set of courses and the track-level prerequisites. | Domain | Course |
| 3 | **Course** | A publishable unit of study with metadata, learning outcomes, estimated duration, language, difficulty, and ordered modules. May be platform-curated or student-owned. | Track | Module |
| 4 | **Module** | An ordered unit within a course (week/unit/theme) grouping topics. | Course | Topic |
| 5 | **Topic** | A coherent subject area within a module grouping lessons and objectives. | Module | Lesson |
| 6 | **Lesson** | The atomic teachable unit: content + objectives + assessments + resources. One lesson version is published at a time. | Topic | Learning Objective, Assessment |
| 7 | **Learning Objective** | A measurable statement of what a learner can do after a lesson (Bloom level, difficulty, code, core flag). Drives prerequisite mapping and QA coverage. | Lesson (or Course) | Concept, Assessment |
| 8 | **Concept / Skill** | An atomic knowledge/skill node in the adaptive prerequisite graph, shared across courses. | — | Assessment (via objective) |
| 9 | **Assessment** | A graded knowledge check (MCQ, T/F, numerical, short answer, essay, programming) linked to objectives, with answer keys and scoring criteria. | Lesson / Course | — |
| 10 | **Academic Source / Reference** | A verified bibliographic and licensing record (OpenStax, Crowell, etc.) with immutable versions, pages, chunks, and evidence. Cited by lessons and assessments. | — | Cited by Lesson/Assessment |

**Rules (PROPOSED):**
- Do not merge entities with similar names: a `Track` is not a `Module`; a `Concept` is not a `LearningObjective` (objective is course-scoped and measurable; concept is domain-scoped and reusable in the adaptive graph); an `Academic Source` is not a student-uploaded material.
- Each level has exactly one stable identifier and one human-readable slug.
- Ordering is explicit (`order_index`) at every level from Track downward.
- A `Course` belongs to exactly one `Track`; a `Track` belongs to exactly one `Domain`.
- A `Lesson` belongs to exactly one `Topic`; a `Topic` belongs to exactly one `Module`.
- `LearningObjective` links to a `Lesson` and/or `Course`; `Concept` is domain-level and reusable.
- `Assessment` links to one or more `LearningObjective`s.
- `Academic Source` is cited by `Lesson`/`Assessment` via `source_key`; verification status is authoritative (`VERIFIED` only after evidence, per `academic_registry.py`).

### 4.1 Mapping to existing database models (PROPOSED, no migration in this task)

| Proposed entity | Existing model (read-only compatibility) | Mapping notes |
|---|---|---|
| Academic Domain | `academic_domains` (`adaptive_learning.py`) | Reuse `key` as stable domain ID. |
| Track / Specialization | **None exists** | New table required (deferred; file-based first). |
| Course | `courses` (`course.py`) | Add `track_id` / `domain_key` FK in migration; `subject_domain` kept for backward compat during transition. |
| Module | `modules` (`course.py`) | Direct 1:1. |
| Topic | `topics` (`study.py`) | Direct 1:1. |
| Lesson | `lessons` + `lesson_versions` (`course.py`, `content.py`) | Direct 1:1; `lesson_versions.state` supplies draft/review/approved/published/archived. |
| Learning Objective | `learning_objectives` (`content.py`) | Direct 1:1; `Concept` is a separate domain-level node. |
| Concept / Skill | `concepts` (`adaptive_learning.py`) | Direct 1:1; link objective ↔ concept via mapping table (new). |
| Assessment | `assessments` / `assessment_questions` (`study.py`) | Direct 1:1. |
| Academic Source | `academic_sources` … `source_chunks` (`academic.py`) | Direct 1:1; `CourseSourceLink` already bridges course content to sources. |

**Compatibility guarantee (DECIDED):** Existing tables, columns, user-owned courses, enrollments, `lesson_progress`, `topic_mastery`, `assessment_attempts`, and `assessment_answers` are preserved. No existing column is dropped or renamed. The file-based `academic-content/` directory is additive: it is a **source** for curated content, not a replacement for the database. Student progress and historical assessments remain safe because they reference database rows (`lessons.id`, `topics.id`, `courses.id`), not files.

---

## 5. Proposed Directory Tree

New root directory: `academic-content/`. This is **additive**; nothing under `backend/`, `frontend/`, `ai/`, `design-system/`, or `docs/` is moved or renamed.

```
academic-content/
├── README.md
├── CONTRIBUTING.md
├── catalog/
│   ├── index.yaml                # Master catalog: domains, tracks, courses (published status, order)
│   └── schemas/
│       ├── domain.schema.json    # JSON Schema for domain.yaml
│       ├── track.schema.json     # JSON Schema for track.yaml
│       ├── course.schema.json    # JSON Schema for course.yaml
│       ├── module.schema.json    # JSON Schema for module.yaml
│       ├── topic.schema.json     # JSON Schema for topic.yaml
│       ├── lesson.schema.json    # JSON Schema for lesson.yaml
│       ├── objective.schema.json # JSON Schema for learning objectives
│       ├── assessment.schema.json# JSON Schema for assessments
│       └── source.schema.json    # JSON Schema for academic sources
├── domains/
│   ├── programming/
│   │   ├── domain.yaml           # Domain metadata (id, key, label, description, language, status)
│   │   ├── README.md             # Human-readable domain overview (scope, pedagogy, representative sources)
│   │   └── tracks/
│   │       ├── computer-science-fundamentals/
│   │       │   ├── track.yaml
│   │       │   └── courses/
│   │       │       ├── intro-programming/
│   │       │       │   ├── course.yaml
│   │       │       │   ├── README.md
│   │       │       │   ├── modules/
│   │       │       │   │   ├── module.yaml
│   │       │       │   │   └── module-01-fundamentals/
│   │       │       │   │       ├── topic.yaml
│   │       │       │   │       └── lessons/
│   │       │       │   │           ├── lesson-01-variables.yaml
│   │       │       │   │           ├── lesson-01-variables.md
│   │       │       │   │           ├── assessments/
│   │       │       │   │           │   └── quiz-01.yaml
│   │       │       │   │           ├── exercises/
│   │       │       │   │           └── resources/
│   │       │       │   └── ...
│   │       │       ├── data-structures/
│   │       │       │   └── course.yaml
│   │       │       └── algorithms/
│   │       │           └── course.yaml
│   │       ├── web-frontend-development/
│   │       │   ├── track.yaml
│   │       │   └── courses/
│   │       │       ├── html-css-fundamentals/
│   │       │       │   └── course.yaml
│   │       │       ├── javascript-interactive/
│   │       │       │   └── course.yaml
│   │       │       └── react-modern/
│   │       │           └── course.yaml
│   │       ├── web-backend-development/
│   │       │   ├── track.yaml
│   │       │   └── courses/
│   │       │       ├── python-backend-basics/
│   │       │       │   └── course.yaml
│   │       │       └── rest-api-design/
│   │       │           └── course.yaml
│   │       ├── database-systems/
│   │       │   ├── track.yaml
│   │       │   └── courses/
│   │       │       ├── relational-databases-intro/
│   │       │       │   └── course.yaml
│   │       │       └── sql-fundamentals/
│   │       │           └── course.yaml
│   │       ├── android-development/
│   │       │   ├── track.yaml
│   │       │   └── courses/
│   │       │       └── android-kotlin-basics/
│   │       │           └── course.yaml
│   │       ├── ios-development/
│   │       │   ├── track.yaml
│   │       │   └── courses/
│   │       │       └── ios-swiftui-basics/
│   │       │           └ course.yaml
│   │       └── cross-platform-mobile-development/
│   │           ├── track.yaml
│   │           └── courses/
│   │               └── flutter-basics/
│   │                   └── course.yaml
│   ├── mathematics/
│   │   ├── domain.yaml
│   │   ├── README.md
│   │   └── tracks/
│   │       ├── calculus-sequence/
│   │       │   └── courses/
│   │       │       └── calculus-1/
│   │       │           └── course.yaml
│   │       └── discrete-mathematics/
│   │           └── courses/
│   │               └── intro-discrete-math/
│   │                   └── course.yaml
│   ├── physics/
│   ├── chemistry/
│   ├── biology/
│   └── ... (additional domains per catalog/index.yaml)
└── sources/
    └── (YAML manifests pointing to verified AcademicSource source_key values)
```

**Design rationale (PROPOSED):**
- Every domain has an independently understandable folder (`domains/<domain-key>/`) containing `domain.yaml` + `README.md` + `tracks/`.
- Every course has its own directory with `course.yaml`; course content is split across separate files (`modules/`, `lessons/`, `assessments/`, `exercises/`, `projects/`, `resources/`) rather than one giant file. This makes diffs reviewable, enables per-file validation, and lets AI agents read a single lesson without parsing a monolith.
- Each module has `module.yaml` with explicit `order_index`; each lesson is separately identifiable (`lesson-<slug>.yaml` + `.md`).
- `catalog/index.yaml` is the single aggregate list consumed by discovery; `catalog/schemas/` holds JSON Schema for validation (no new runtime dependencies beyond what's already used for Pydantic/JSONSchema validation).
- A `sources/` directory holds lightweight YAML manifests that reference verified `AcademicSource.source_key` values (traceability without duplicating bibliographic data).

---

## 6. File Naming Standards

**Naming conventions (PROPOSED):**
- Directories and files: `kebab-case`, lowercase, ASCII only (e.g. `web-frontend-development`, `lesson-01-variables.yaml`).
- Stable identifiers (`id` fields): `kebab-case` at domain/track/course/module/topic/lesson level; `SCREAMING_SNAKE` or dotted codes for objectives (e.g. `LO-PROG-01`, `CSF-LO-03`).
- Lesson files: `lesson-<two-digit-order>-<slug>.yaml` for metadata and `lesson-<two-digit-order>-<slug>.md` for narrative content. Pair shares the same base name.
- Assessment files: `assessment-<two-digit-order>-<slug>.yaml`.
- Exercise/project/resource files: `exercise-*.yaml|md`, `project-*.yaml|md`, `resource-*.yaml|md|pdf`.
- Metadata files always `.yaml`; narrative/long-form content `.md`; machine schemas `.schema.json`.

**Bilingual Arabic/English organization (PROPOSED):**
- Metadata (`*.yaml`) fields are language-mapped: `title: { en: "...", ar: "..." }`, `description: { en: "...", ar: "..." }`.
- Narrative content: `lesson-01-variables.en.md` and `lesson-01-variables.ar.md` side by side; the `lang` field in `course.yaml`/`lesson.yaml` declares the primary language; `rtl: true` for Arabic.
- API identifiers, DB column names, source keys, and code identifiers remain English only (per DECISION_LOG FD-7: "does not translate API identifiers, DB fields, or code identifiers").

**Versioning (PROPOSED):**
- `course.yaml` carries `version` (semver, e.g. `1.0.0`) and `status` (`draft | review | approved | published | archived`, mirroring `lesson_versions.state`).
- `lesson.yaml` carries `version` and `status`.
- Content changes increment the patch version; breaking structural changes increment minor/major.
- Immutable history is kept by never overwriting a published file in place: new versions are new files or new `version` entries (mirrors `LessonVersion` immutability and `DECISION_LOG.md` FD-17 evidence immutability).

---

## 7. Content Schemas and Metadata

### 7.1 Format selection (PROPOSED: YAML + Markdown + JSON Schema)

| Format | Role | Rationale |
|---|---|---|
| YAML | All metadata (`domain.yaml`, `track.yaml`, `course.yaml`, `module.yaml`, `topic.yaml`, `lesson.yaml`, `assessment.yaml`, `source.yaml`) | Human-editable, comment-friendly, maps cleanly to Pydantic/dict, widely understood by developers and content authors, AI-agent readable. No new dependency: PyYAML is a standard Python library already typical in FastAPI projects; validation via JSON Schema. |
| Markdown | Lesson narrative, exercises, domain/README, track/README | Author-friendly, version-control friendly diffs, readable in any editor. |
| JSON Schema (`catalog/schemas/*.schema.json`) | Validation contracts for every YAML metadata file | Deterministic validation without AI; machine-checkable; AI agents can validate before proposing changes. |

Evaluation (PROPOSED):
- **JSON** was rejected as the primary authoring format: verbose, no comments, hostile to non-technical academic authors, poor diff experience.
- **Pure Markdown** (frontmatter-only) was rejected for course/track/domain metadata: frontmatter becomes unwieldy at the catalog scale and does not express the domain → track → course nesting cleanly.
- **No new dependencies:** JSON Schema validation can reuse the existing validation layer (`CONTENT_QUALITY_STANDARD.md` deterministic checks) and Pydantic models already in the backend.

### 7.2 Standard metadata schemas

**Domain metadata (`domains/<key>/domain.yaml`)** — required fields:
- `id` (stable slug, e.g. `programming`)
- `key` (DB-friendly key, matches `academic_domains.key`)
- `label` (`{ en, ar }`)
- `description` (`{ en, ar }`)
- `language` (primary, e.g. `en`)
- `status` (`active | inactive | planned`)
- `sources` (list of `source_key` references to `academic_sources`)
- `version`, `created_at`, `updated_at`
- `coverage` (informational: computed from verified sources + authored concepts; not hand-edited)

**Track metadata (`domains/<key>/tracks/<slug>/track.yaml`)** — required fields:
- `id`, `key`
- `domain_id` (references domain)
- `label` (`{ en, ar }`), `description` (`{ en, ar }`)
- `order_index`
- `difficulty_level` (`beginner | intermediate | advanced`)
- `estimated_hours`
- `prerequisites` (list of track IDs)
- `courses` (ordered list of course IDs/slugs)
- `status`, `version`

**Course metadata (`.../courses/<slug>/course.yaml`)** — required fields:
- `id` (stable course ID)
- `key` (DB-friendly slug)
- `domain_id`, `track_id`
- `title` (`{ en, ar }`), `description` (`{ en, ar }`)
- `language` (`en | ar`), `primary_language`
- `difficulty_level` (`beginner | intermediate | advanced`)
- `estimated_hours`, `estimated_minutes`
- `prerequisites` (course IDs)
- `learning_outcomes` (list of `{ statement, bloom_level }`)
- `modules` (ordered list of module refs)
- `assessments` (list of assessment refs)
- `sources` (list of `source_key`)
- `version`, `status` (`draft | review | approved | published | archived`)
- `is_platform_curated` (boolean — distinguishes curated platform courses from student-owned/uploaded)
- `owner_type` (`platform | student`), `owner_id` (nullable for platform courses)
- `created_at`, `updated_at`, `published_at`

**Module metadata (`.../modules/<slug>/module.yaml`)**:
- `id`, `course_id`, `order_index`, `title`, `description`, `estimated_hours`, `prerequisites` (module IDs), `topics` (ordered), `status`

**Topic metadata (`.../topics/<slug>/topic.yaml`)**:
- `id`, `module_id`, `order_index`, `title`, `description`, `objectives` (objective codes), `lessons` (ordered), `status`

**Lesson metadata (`.../lessons/lesson-XX-<slug>.yaml`)**:
- `id`, `topic_id`, `order_index`, `title`, `content_file` (`.md` filename), `content_type`, `estimated_minutes`, `objectives` (codes), `assessments` (refs), `sources` (`source_key` list), `is_published`, `status`, `version`, `language`, `rtl`

**Assessment metadata (`.../assessments/assessment-XX-<slug>.yaml`)**:
- `id`, `lesson_id` or `course_id`, `title`, `assessment_type` (`mcq | multiple_select | true_false | short_answer | numerical | math_expression | programming | language | conceptual`), `difficulty`, `time_limit_minutes`, `questions` (ordered), `scoring_criteria`, `sources`, `is_mock_exam`, `status`, `version`

**Academic Reference (`sources/<source_key>.yaml`)**:
- `source_key` (matches `academic_sources.source_key`), `title`, `authors`, `publisher`, `year`, `edition`, `doi`, `url`, `domain`, `topics`, `language`, `source_type`, `license_name`, `license_url`, `commercial_use_allowed`, `verification_status` (`NEEDS_VERIFICATION | VERIFIED | REJECTED`), `verification_notes`, `content_sha256`, `last_verified_at`
- Note: this file is a **manifest mirror** of the `AcademicSource` DB record; the DB remains authoritative. The YAML manifest enables file-based discovery and review before a source is ingested into the DB.

---

## 8. Single Source of Truth Strategy

### 8.1 Authoritative sources by content type

| Content type | Authoritative source | Notes |
|---|---|---|
| Curated platform courses / tracks / domains | `academic-content/` files (YAML) + publishing pipeline | New; `catalog/index.yaml` is the aggregate index |
| Student-owned courses / uploaded materials | Database (`courses`, `uploaded_materials`) | Existing behavior preserved |
| Verified academic sources / references | `academic_sources` DB table (`backend/app/models/academic.py`) | `academic_registry.py` is the write path; `VERIFIED` only after evidence |
| Student progress, enrollments, mastery, attempts | Database (existing tables) | Untouched; safe |
| Learning objectives (course-scoped) | `learning_objectives` DB table (`content.py`) | Existing; linked to file-based courses via publishing pipeline |
| Concepts / adaptive graph | `concepts` / `concept_prerequisites` DB tables (`adaptive_learning.py`) | Existing; file-based courses map objectives → concepts |

### 8.2 Curated vs. student-owned distinction (PROPOSED)

- `course.yaml` has `is_platform_curated: boolean` and `owner_type: platform | student`.
- Platform-curated courses are authored under `academic-content/domains/...`, reviewed, approved, and published through a pipeline. They are visible in the public catalog.
- Student-owned courses are created via the existing `POST /courses` endpoint, owned by a user, and private by default until published (`is_published`). They are **not** under `academic-content/`.
- Uploaded materials (`uploaded_materials`) remain student-owned evidence, never curated platform content.

### 8.3 Ingestion model: publishing pipeline (PROPOSED, not implemented)

Authored files are **not** read directly at runtime by the backend, nor imported wholesale into PostgreSQL without a process. Recommended flow:

1. Author creates/edits files under `academic-content/`.
2. CI or a management command validates all YAML against `catalog/schemas/*.schema.json` (deterministic checks: required fields, ID uniqueness, referential integrity of prerequisites, `source_key` resolution against `academic_sources`).
3. A publishing pipeline imports validated, approved content into the database (`courses`, `modules`, `topics`, `lessons`, `learning_objectives`, `lesson_versions` with state `approved`/`published`), creating `CourseSourceLink` rows for cited sources.
4. Only `published` versions are visible to students; `draft`/`review`/`approved` are instructor-facing (mirrors Content Studio workflow).
5. The pipeline is idempotent and additive: re-publishing updates existing rows; student progress references stable lesson IDs and is preserved.

### 8.4 Safety of existing data (DECIDED)

- No existing database record is deleted, altered, or re-keyed by this proposal.
- Student progress (`lesson_progress`, `topic_mastery`), enrollments, assessment attempts/answers, and conversations remain tied to their existing integer IDs.
- The file-based directory is purely additive until a pipeline is built and verified.
- No migrations are implemented in this task; migration implications are described in Section 14 only.

### 8.5 Integration touchpoints (PROPOSED)

- **Backend domain services:** `domain_service.py` (`backend/app/services/domain_service.py`) reads domain catalog + coverage; extended to also read `academic-content/catalog/index.yaml` as a cross-check.
- **Academic source registry:** `academic_registry.py` (`backend/app/services/academic_registry.py`) remains the write path for `AcademicSource`; `VERIFIED` only with evidence (never marks content verified without verification evidence).
- **Content Studio:** Existing `LessonVersion`, `ContentReview`, `ContentValidationRecord` workflow governs publication state; reused unchanged.
- **Course management:** Existing `courses.py` API unchanged; published platform courses from the pipeline appear through the same `/courses` endpoints.
- **Frontend discovery:** `/discover` (`discover/page.tsx`) and `/learn/[domain]` consume `/api/domains` and `/courses/public`; no filesystem exposure to students.
- **AI retrieval/tutoring:** RAG over `material_chunks` and `source_chunks` unchanged; file-based curriculum provides structure, not retrieved evidence.

---

## 9. Backend and Database Integration

### 9.1 Consuming services (PROPOSED)
- `backend/app/services/domain_service.py` — domain catalog + coverage (already exists; extended to reconcile against `academic-content/catalog/index.yaml`).
- `backend/app/services/academic_registry.py` — academic source registry write path (unchanged).
- `backend/app/services/course.py` — course CRUD (unchanged; gains `track_id`/`domain_key` via future migration).
- `backend/app/services/content.py` — Content Studio versioning/review/validation (unchanged).
- New service (future): content-pipeline import/validation service reading `academic-content/`.

### 9.2 Database implications (PROPOSED, no migration in this task)
- New table `tracks` (domain_id FK, key, label, order_index, difficulty, estimated_hours, status).
- `courses.track_id` FK → `tracks.id`; `courses.domain_key` (denormalized for discovery queries) or join via tracks.
- Objective ↔ Concept mapping table (`course_objective_concepts` or similar) to join the two hierarchies.
- `is_platform_curated`, `owner_type` on `courses`.
- All additive; existing columns preserved.

### 9.3 API contracts (PROPOSED)
- No existing API route modified.
- New endpoints (future): `GET /api/content/catalog`, `GET /api/content/domains/{key}`, `GET /api/content/tracks/{key}`, `GET /api/content/courses/{key}` serving published file-based curriculum, distinct from user-owned `/api/courses`.
- Backend service that consumes content: the publishing-pipeline import service; runtime reads from DB after import.

---

## 10. Frontend and UX Integration

### 10.1 Student-facing navigation hierarchy (PROPOSED)

```
Discover → Academic Domain → Track → Course → Module → Lesson
```

Routes (aligned with `AQVERA_UX_BLUEPRINT.md`):
- `/discover` — domains + published courses (existing).
- `/learn/[domain]` — domain landing (existing).
- `/learn/[domain]/tracks/[track]` — track detail (new).
- `/courses/[id]` — course workspace (existing).
- `/courses/[id]/modules/[module]` — module detail (new).
- `/courses/[id]/modules/[module]/lessons/[lesson]` — lesson view (new).

### 10.2 UX requirements (PROPOSED)

| Area | Requirement |
|---|---|
| Course discovery | Search + domain/difficulty/status filters (existing on `/discover`); honest empty states |
| Search and filtering | URL-persisted filters; no fabricated results |
| Domain navigation | Domain → track → course breadcrumbs; coverage badge (`ready`/`partial`/`unavailable`, existing `EduDomainHeader`) |
| Course cards | `EduCourseCard` pattern: title, domain, difficulty badge, module/lesson counts, progress bar, archived badge |
| Course details | Metadata grid, syllabus (`EduCourseCurriculum`: modules → topics → lessons), publishing status |
| Curriculum presentation | Ordered modules/topics/lessons; owner-only edit actions; "no modules recorded yet" empty state |
| Learning progress | `lesson_progress` + `topic_mastery`; percent-complete rollup (existing backend, partial frontend) |
| Breadcrumbs | Discover > Domain > Track > Course > Module > Lesson (not filesystem paths) |
| Mobile responsiveness | Breakpoints per `MASTER.md` / blueprint (360–390 / 768 / 1024 / 1280 / 1440); drawer nav mobile |
| Arabic RTL / English LTR | `dir`/`lang` on `<html>`, logical CSS properties, RTL-aware icons (directional mirrored, non-directional not) |
| Content states | initial, loading, empty, populated, partial, success, validation error, server error, offline, disabled, unauthorized, destructive confirmation (per `UI_STATE_MATRIX.md`) |

### 10.3 Preservation (DECIDED)
- The filesystem structure under `academic-content/` is **never exposed directly to students**; students see routes and database-backed content only.
- Existing UI components and styling are unchanged; no new design language (per `MASTER.md` design-language restrictions).
- WCAG 2.2 AA, responsive behavior, and accessibility standards continue to apply.

---

## 11. AI Agent Contribution Guidelines

An AI agent must be able to answer these questions from the repository:

| Question | Answer |
|---|---|
| Where is a domain defined? | `academic-content/domains/<key>/domain.yaml`; backend catalog in `backend/app/services/domain_service.py` `_DOMAIN_SEEDS` + `academic_domains` table |
| Where do I add a new track? | `academic-content/domains/<key>/tracks/<slug>/track.yaml`; register in `catalog/index.yaml` |
| Where do I add a new course? | `academic-content/domains/<key>/tracks/<slug>/courses/<slug>/course.yaml` |
| Where do I add a lesson? | `.../courses/<slug>/lessons/lesson-XX-<slug>.yaml` + `.md` |
| Where is the schema? | `academic-content/catalog/schemas/<entity>.schema.json` |
| Where is validation implemented? | `CONTENT_QUALITY_STANDARD.md` deterministic checks (`backend/app/services/content.py`, `ContentValidationRecord`); CI schema validation (future pipeline) |
| How is academic content published? | Content Studio workflow: draft → review → approved → published → archived (`lesson_versions.state`, `ContentReview`) |
| Which backend service consumes this content? | `domain_service.py` (catalog), `academic_registry.py` (sources), future content-pipeline import service |
| Which frontend API displays it? | `frontend/src/lib/api.ts` (`listDomains`, `getDomain`, `listPublicCourses`); `/api/domains`, `/courses/public` |

### 11.1 Dependency inspection rule (PROPOSED)
Before modifying any module, an agent must:
1. Read the module and its imports.
2. Check `AGENTS.md` coding conventions and `DECISION_LOG.md` for related decisions.
3. Check `FEATURE_REGISTRY.md` for feature status (do not present planned as working).
4. Check the relevant `docs/` document for the decision status (DECIDED/PROPOSED/OPEN/DEFERRED).
5. Confirm no circular dependency is introduced (per `DOMAIN_BOUNDARIES.md` dependency rule).

### 11.2 Contribution instructions (PROPOSED)
- All metadata files validated against `catalog/schemas/*.schema.json` before a PR.
- New domains require: `domain.yaml`, `README.md`, `catalog/index.yaml` entry, and reconciliation with `domain_service.py` `_DOMAIN_SEEDS` and `academic_registry.py` `ACADEMIC_DOMAINS` to eliminate duplication (see Section 3.1).
- Academic sources are never marked `VERIFIED` without recorded evidence (`mark_verified` requires `notes`).
- No fabricated lessons, courses, or source claims; structural examples only unless content is authored and reviewed.
- Document decisions in `DECISION_LOG.md`; update `FEATURE_REGISTRY.md` status when a feature becomes operational.

---

## 12. Programming Domain Example

Structural examples only. These are **not** fabricated lessons and do not claim the courses exist. They illustrate the proposed hierarchy for the Programming domain.

```
academic-content/
└── domains/
    └── programming/
        ├── domain.yaml                      # id: programming, key: programming
        ├── README.md
        └── tracks/
            ├── computer-science-fundamentals/
            │   ├── track.yaml
            │   └── courses/
            │       ├── programming-fundamentals/
            │       │   └── course.yaml      # CS101-style: variables, control flow, functions
            │       └── discrete-mathematics-for-cs/
            │           └── course.yaml
            ├── web-frontend-development/
            │   ├── track.yaml
            │   └── courses/
            │       ├── html-css-fundamentals/
            │       │   └── course.yaml
            │       ├── javascript-interactive/
            │       │   └── course.yaml
            │       └── react-modern/
            │           └── course.yaml
            ├── web-backend-development/
            │   ├── track.yaml
            │   └── courses/
            │       ├── python-backend-basics/
            │       │   └── course.yaml
            │       └── rest-api-design/
            │           └── course.yaml
            ├── database-systems/
            │   ├── track.yaml
            │   └── courses/
            │       ├── relational-databases-intro/
            │       │   └── course.yaml
            │       └── sql-fundamentals/
            │           └── course.yaml
            ├── android-development/
            │   ├── track.yaml
            │   └── courses/
            │       └── android-kotlin-basics/
            │           └── course.yaml
            ├── ios-development/
            │   ├── track.yaml
            │   └── courses/
            │       └── ios-swiftui-basics/
            │           └── course.yaml
            └── cross-platform-mobile-development/
                ├── track.yaml
                └── courses/
                    └── flutter-basics/
                        └── course.yaml
```

Each `course.yaml` contains: `id`, `title`, `description`, `difficulty_level`, `estimated_hours`, `prerequisites`, `learning_outcomes`, ordered `modules`, `sources`, `version`, `status`, `is_platform_curated: true`. Each module has `module.yaml` with `order_index`; each lesson has a separate YAML + Markdown pair. Objectives and assessments are linked by code/ref; academic sources are referenced by `source_key` (e.g. `sicp`, `think-python-2e` from `academic_registry.py`) with verification status honored.

**Object-oriented programming, data structures and algorithms, and web tracks** follow the same shape: separate `course.yaml` per course, separate lesson files, shared concept graph mapping to `concepts` table where applicable.

---

## 13. Content Quality and Licensing

### 13.1 Quality states (PROPOSED)
Every lesson version carries `status` ∈ {`draft`, `review`, `approved`, `published`, `archived`}, mirroring `lesson_versions.state` (`backend/app/models/content.py:42`). Only `published` is visible to students. `ContentValidationRecord` deterministic checks (`CONTENT_QUALITY_STANDARD.md`): objective coverage, content present, citation integrity (`[source_key]` resolves to a known `AcademicSource`). AI-assisted review is flagged, never confers "verified". Human-in-the-loop: instructor review decision (`ContentReview`: approved | rejected | changes_requested) required before publication.

### 13.2 Source traceability (PROPOSED)
- Citations use `[source_key]` notation; each `source_key` must resolve to an `academic_sources` row (`verification_status`).
- `CourseSourceLink` (`backend/app/models/academic.py:294`) already maps course/lesson/topic/module to sources with page ranges; reused.
- `AcademicSource.verification_status` is `VERIFIED` only after origin, edition, content, and license confirmed (`mark_verified` requires `notes`). Content is never marked verified without actual verification evidence.
- `content_sha256` on sources; immutability of versions/pages/chunks.

### 13.3 Licensing metadata (PROPOSED)
Each source record carries `license_name`, `license_url`, `commercial_use_allowed`. `file_reference` points to the stored file. Non-commercial (CC BY-NC-SA) sources are flagged and not bulk-ingested without an explicit licensing decision (see `_OPENSTAX_NC` notes in `academic_registry.py`).

### 13.4 Compatibility with existing ingestion/retrieval (PROPOSED)
- File-based curriculum is structure; evidence/retrieval remains over `material_chunks` and `source_chunks` (BM25; pgvector planned). No conflict.
- The publishing pipeline maps file-based objectives/lessons to DB rows; `material_chunks` remain student-uploaded evidence and are never treated as curriculum.

---

## 14. Migration Plan

Staged, incremental, additive. No legacy code is deleted until its replacement is verified. No migrations are implemented in this task.

| Stage | Files/components affected | Dependencies | Breaking changes | DB implications | Tests required | Rollback | Acceptance criteria |
|---|---|---|---|---|---|---|---|
| **1 — Directory + schemas (this proposal)** | Create `academic-content/{README,CONTRIBUTING,catalog,index.yaml,schemas/,domains/programming/...}` | None | None | None | Schema validation CI passes; example files validate | Delete `academic-content/` (additive, no code depends on it) | Directory tree matches Section 5; schemas validate example files |
| **2 — Reconcile domain catalogs** | `domain_service.py` `_DOMAIN_SEEDS`, `academic_registry.py` `ACADEMIC_DOMAINS`, `sections.ts` `ACADEMIC_SECTIONS`, `types.ts` `ToolDomain` | Stage 1 | Key normalization may change `subject_domain` string matches in frontend filters | None (read-only seeds) | Domain coverage endpoint returns consistent keys; `/discover` filters work | Revert seed lists | One canonical domain key set; no duplicate catalogs |
| **3 — Track entity (design only)** | New `tracks` table + `courses.track_id` (future migration) | Stage 2 | None additive | New table + FK | `tracks` CRUD tests; course→track association tests | Migration is additive; drop new table | `tracks` table queryable; courses associate to tracks |
| **4 — Objective↔Concept mapping** | New mapping table; `courses.domain_key` denormalization | Stage 3 | None additive | New table + column | Mapping integrity tests; path engine uses mapping | Drop mapping table | Adaptive path can resolve course lessons → concepts |
| **5 — Publishing pipeline** | New import/validation service; CI gate | Stages 1–4 | None (separate endpoint) | Additive import writes to `courses`/`modules`/`topics`/`lessons`/`lesson_versions` | Pipeline end-to-end test on fixture domain; no student data mutation | Pipeline runs in dry-run; import disabled by config flag | Published file-based course appears in `/courses/public`; student progress untouched |
| **6 — Frontend track/course/module/lesson routes** | New pages/components (routes per Section 10) | Stage 5 | None | None | Playwright E2E for discover→track→course→module→lesson | Routes removed; no DB impact | Navigation hierarchy works; states (loading/empty/error) correct |

**Rollback principle:** Every stage is additive or configuration-flagged. Rollback = disable feature flag / remove new directory / revert seed lists. No `DROP TABLE` on existing tables.

---

## 15. Risk Register

| ID | Risk | Likelihood | Impact | Mitigation | Status |
|---|---|---|---|---|---|
| R1 | Multiple domain catalogs drift again after reconciliation | Medium | High | Single `catalog/index.yaml` as canonical; CI test asserts key consistency across `sections.ts`, `_DOMAIN_SEEDS`, `ACADEMIC_DOMAINS` | OPEN |
| R2 | Publishing pipeline imports bad/partial curriculum into DB | Low | High | Idempotent additive import, dry-run mode, feature flag, schema validation before import | PROPOSED |
| R3 | Student progress references lesson IDs that change during import | Low | High | Stable lesson IDs; import never renames existing DB rows; only inserts new published versions | DECIDED (compatibility) |
| R4 | Frontend `subject_domain` string filter breaks on key normalization | Medium | Medium | Replace free-text filter with domain-key FK; keep backward-compatible fallback during transition | OPEN |
| R5 | Content marked "verified" without evidence | Low | Critical | `mark_verified` requires `notes`; CI asserts no source is VERIFIED without `verification_notes`/`content_sha256` | DECIDED (existing `academic_registry.py`) |
| R6 | AI agent treats planned features as implemented | Medium | High | `FEATURE_REGISTRY.md` status checks; document marks everything PROPOSED unless implemented | DECIDED (this task) |
| R7 | Duplicate abstractions (track vs module vs course confusion) | Medium | Medium | Clear entity-responsibility table (Section 4); contribution guidelines | PROPOSED |

---

## 16. Testing and Validation Strategy

- **Schema validation (unit):** Every YAML metadata file under `academic-content/` validates against `catalog/schemas/*.schema.json`. CI gate; fail on invalid example files.
- **Domain-catalog consistency (integration):** Test asserts the canonical domain key set is identical across `catalog/index.yaml`, `domain_service.py` `_DOMAIN_SEEDS`, `academic_registry.py` `ACADEMIC_DOMAINS`, and `sections.ts` `ACADEMIC_SECTIONS`.
- **Referential integrity (unit):** `course.yaml` `prerequisites` reference existing course IDs; `module.yaml`/`topic.yaml`/`lesson.yaml` order indices are unique and contiguous within parent; `source_key` values resolve to `academic_sources` rows (or are flagged `NEEDS_VERIFICATION`).
- **Source verification evidence (unit):** No `AcademicSource` row is `VERIFIED` without `verification_notes`; mirrors `mark_verified` contract.
- **Compatibility (integration):** Existing backend test suite (`pytest`) unchanged and still passes; no existing table/column modified; student progress, enrollments, attempts untouched.
- **E2E (Playwright):** Discover → Domain → Track → Course → Module → Lesson navigation; loading/empty/error states; RTL toggle; mobile/tablet/desktop breakpoints.
- **AI-agent readability (review):** Agent can locate domain/track/course/lesson/schema/validation/publish/consumer answers from Section 11 table without executing code.

Tests are **planned, not written** in this task (no implementation).

---

## 17. Open Architectural Decisions

| # | Decision | Status | Rationale / what is needed |
|---|---|---|---|
| O1 | Single canonical domain key set and reconciliation of `sections.ts` / `_DOMAIN_SEEDS` / `ACADEMIC_DOMAINS` / `ToolDomain` | PROPOSED | Requires choosing which catalog owns each key and updating all four; user input on preferred keys (e.g. `statistics` vs `probability_statistics`) |
| O2 | `tracks` table schema and `courses.track_id` migration | OPEN | Deferred to migration stage 3; depends on PostgreSQL provisioning decision |
| O3 | Objective ↔ Concept mapping table design | OPEN | Needs to join Content Studio objectives with adaptive concepts without circular deps |
| O4 | Publishing pipeline implementation (import service + CI gate + feature flag) | OPEN | Not implemented; design only in this proposal |
| O5 | Frontend routes for track/module/lesson detail | OPEN | UI design per `MASTER.md` and `UI_STATE_MATRIX.md`; not implemented |
| O6 | Bilingual content fallbacks (Arabic missing → English fallback) | OPEN | Needs i18n strategy (`translations.ts` exists for UI; content-level fallback TBD) |
| O7 | Whether `catalog/index.yaml` is consumed at runtime by backend or only at publish time | PROPOSED | Publish-time only recommended; runtime reads DB |
| O8 | Primary key convention divergence (UUID in docs vs Integer in code) | DEFERRED | Documented in Section 3.8; out of scope for this content architecture |

---

## Conclusion

This proposal defines a clean, scalable academic content architecture (Domain → Track → Course → Module → Topic → Lesson → Learning Objective → Concept/Skill → Assessment → Academic Source), a new additive `academic-content/` directory with YAML/Markdown/JSON Schema standards, a single-source-of-truth strategy that keeps existing database records and student data safe, frontend navigation and UX requirements, AI-agent contribution guidelines, a programming-domain structural example, content-quality/licensing rules, a six-stage incremental migration plan, a risk register, and a testing strategy.

**No application code, database model, migration, API contract, frontend component, or styling was changed or created as part of this task.** The only file created is this proposal. It awaits a separate architecture review and an explicit implementation task before anything is built.