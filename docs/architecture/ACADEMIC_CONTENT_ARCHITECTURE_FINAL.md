# AQVERA — Academic Content Architecture Final

`docs/architecture/ACADEMIC_CONTENT_ARCHITECTURE_FINAL.md`

**Branch:** `release/15-user-launch`  
**Status:** Implementation-ready architecture (documentation only — no code changes)  
**Decision-marking convention:** `DECIDED` (confirmed by existing project constraints), `PROPOSED` (recommended, not approved), `OPEN` (requires further investigation), `DEFERRED` (intentionally postponed), per `AGENTS.md` and `DECISION_LOG.md`.

---

## 1. Executive Architecture Summary

AQVERA is an AI-powered adaptive academic learning platform (FastAPI backend, Next.js frontend, `ai/` subsystem, SQLite dev / PostgreSQL target). The core student journey (auth, courses, modules, topics, lessons, assessments, topic mastery, AI tutor, diagnostics, learning paths) is implemented and tested. What is missing is a **curated, versioned, domain-structured academic content layer** with a single source of truth.

This document finalizes the architecture proposed in `ACADEMIC_CONTENT_ARCHITECTURE_PROPOSAL.md`. It makes explicit, technically justified decisions for:

1. The academic entity model (Domain → Track → Course → Module → Topic → Lesson, with Concepts/Objectives/Assessments/Sources as many-to-many linked nodes, not a forced linear tree).
2. Single source of truth for curated platform content (`academic-content/` YAML files) vs. student-owned content (database).
3. Content Studio integration: file-based authoring for platform-curated content, database-based authoring for instructor/student content, both publishing through the same `lesson_versions` workflow.
4. AI and retrieval integration: source-grounded explanations via `CourseSourceLink` and `SourceChunk`, adaptive learning via the `Concept` → `ConceptPrerequisite` graph.

**No application code, database models, migrations, APIs, or frontend components are modified by this document.** It is an implementation-ready specification for subsequent engineering tasks.

---

## 2. Final Academic Entity Model

### 2.1 Entity Definitions and Relationships

The model distinguishes two trees that share nodes through many-to-many links:

**Tree 1 — Academic Catalog (authoring/publishing):**
```
Domain → Track → Course → Module → Topic → Lesson
```

**Tree 2 — Adaptive Knowledge Graph (student-facing sequencing):**
```
Domain → Subject → Concept (→ ConceptPrerequisite graph)
```

**Cross-links (many-to-many, not forced into a tree):**
- `Lesson ↔ LearningObjective` (1:N; objective is lesson-scoped)
- `LearningObjective ↔ Concept` (many-to-many via mapping table; connects catalog to adaptive graph)
- `Lesson ↔ Assessment` (1:N; assessment is lesson-scoped)
- `Lesson ↔ Academic Source` (many-to-many via `CourseSourceLink`; already exists)
- `Assessment ↔ Academic Source` (many-to-many via `CourseSourceLink`)
- `Lesson ↔ Exercise` (1:N)
- `Lesson ↔ Project` (1:N)
- `Lesson ↔ Resource` (1:N)

| Entity | Responsibility | Parent(s) | Child(s) | Links to |
|--------|--------------|-----------|----------|----------|
| **Academic Domain** | Broad field of study; owns coverage status and track set | — | Track | Subject (adaptive), Academic Source |
| **Track / Specialization** | Coherent program within a domain; owns ordered course set | Domain | Course | — |
| **Course** | Publishable unit with metadata, outcomes, duration, language, difficulty | Track | Module | Learning Objective, Assessment, Academic Source |
| **Module** | Ordered unit within a course grouping topics | Course | Topic | — |
| **Topic** | Coherent subject area within a module grouping lessons | Module | Lesson | — |
| **Lesson** | Atomic teachable unit: content + objectives + assessments + resources | Topic | Learning Objective, Assessment, Exercise, Project, Resource | Academic Source |
| **Learning Objective** | Measurable statement (Bloom level, difficulty, code, core flag) | Lesson | Concept (via mapping), Assessment | Concept |
| **Concept / Skill** | Atomic knowledge node in adaptive prerequisite graph (domain-scoped, reusable) | Subject | — | Learning Objective (via mapping), Assessment |
| **Assessment** | Graded knowledge check linked to objectives | Lesson / Course | — | Learning Objective, Concept, Academic Source |
| **Exercise** | Practice item linked to a lesson | Lesson | — | — |
| **Project** | Capstone/practical item linked to a lesson | Lesson | — | — |
| **Resource** | Supporting material (reading, link, file) linked to a lesson | Lesson | — | Academic Source |
| **Academic Source** | Verified bibliographic + licensing record | — | — | Cited by Lesson/Assessment/Resource |

**Key rule (DECIDED):** Concepts and LearningObjectives are NOT the same entity. A `LearningObjective` is course/lesson-scoped and measurable (drives QA coverage and prerequisites within a course). A `Concept` is domain-scoped and reusable in the adaptive prerequisite graph (drives student mastery tracking and learning path sequencing). They are linked by a mapping table, never merged.

### 2.2 Mapping to Existing Database Models

| Entity | Existing Model | Table | Mapping Notes |
|--------|---------------|-------|---------------|
| Academic Domain | `AcademicDomain` (`adaptive_learning.py`) | `academic_domains` | Direct 1:1; `key` is the stable domain ID |
| Subject | `Subject` (`adaptive_learning.py`) | `subjects` | Direct 1:1; belongs to a domain |
| Concept / Skill | `Concept` (`adaptive_learning.py`) | `concepts` | Direct 1:1; prerequisite graph via `concept_prerequisites` |
| Track / Specialization | **None exists** | — | **NEW TABLE REQUIRED** (`tracks`) |
| Course | `Course` (`course.py`) | `courses` | Direct 1:1; add `track_id` FK; `subject_domain` kept for backward compat |
| Module | `Module` (`course.py`) | `modules` | Direct 1:1 |
| Topic | `Topic` (`study.py`) | `topics` | Direct 1:1 |
| Lesson | `Lesson` (`course.py`) + `LessonVersion` (`content.py`) | `lessons`, `lesson_versions` | Direct 1:1; `lesson_versions.state` = draft/review/approved/published/archived |
| Learning Objective | `LearningObjective` (`content.py`) | `learning_objectives` | Direct 1:1 |
| Objective ↔ Concept mapping | **None exists** | — | **NEW TABLE REQUIRED** (`course_objective_concepts` or `learning_objective_concepts`) |
| Assessment | `Assessment` (`study.py`) | `assessments`, `assessment_questions` | Direct 1:1 |
| Academic Source | `AcademicSource` (`academic.py`) | `academic_sources`, `source_versions`, `source_pages`, `source_chunks`, `course_source_links` | Direct 1:1; `CourseSourceLink` already bridges content to sources |

**Compatibility guarantee (DECIDED):** No existing table, column, or row is modified or dropped. New tables (`tracks`, objective↔concept mapping) are additive. Student progress (`lesson_progress`, `topic_mastery`, `student_concept_mastery`), enrollments, assessment attempts/answers remain on existing integer IDs.

### 2.3 Stable Identifier Conventions (DECIDED)

| Level | ID Format | Example | Scope |
|-------|-----------|---------|-------|
| Domain | `kebab-case` | `programming` | Global, matches `academic_domains.key` |
| Track | `kebab-case` | `web-frontend-development` | Within domain |
| Course | `kebab-case` | `intro-programming` | Within track |
| Module | `kebab-case` | `module-01-fundamentals` | Within course |
| Topic | `kebab-case` | `variables-and-types` | Within module |
| Lesson | `lesson-<NN>-<slug>` | `lesson-01-variables` | Within topic |
| Learning Objective | `SCREAMING_SNAKE` or dotted | `LO-PROG-01`, `CSF.LO.03` | Within course |
| Assessment | `assessment-<NN>-<slug>` | `assessment-01-quiz` | Within lesson/course |
| Exercise/Project/Resource | `exercise-<NN>-<slug>` etc. | `exercise-01-loops` | Within lesson |
| Academic Source | `source_key` (kebab-case) | `crowell-mechanics` | Global, matches `academic_sources.source_key` |

**Slug rule (DECIDED):** All IDs are kebab-case, lowercase, ASCII only. API identifiers, DB column names, and source keys remain English only (per existing convention: no translation of technical identifiers).

---

## 3. Source-of-Truth Decisions

### 3.1 Authoritative Sources by Content Type

| Content Type | Authoritative Source | Write Path | Read Path |
|-------------|---------------------|------------|-----------|
| Curated platform domains/tracks/courses/modules/lessons | `academic-content/` YAML files | File edit → CI validation → publishing pipeline → DB | Backend API (`/api/courses/public`, `/api/domains`) |
| Student-owned courses | Database (`courses` table) | `POST /courses` API | Backend API (`/api/courses`) |
| Instructor-created courses | Database (`courses` table) | `POST /courses` API | Backend API (`/api/courses`) |
| Verified academic sources / references | `academic_sources` DB table | `academic_registry.py` (`seed_registry`, `mark_verified`) | Backend API (`/api/academic/*`) |
| Student progress, enrollments, mastery, attempts | Database (existing tables) | Existing services | Existing APIs |
| Content versions & publishing state | `lesson_versions` + `ContentReview` + `ContentValidationRecord` | Content Studio API / publishing pipeline | Existing Content Studio API |
| Frontend domain catalog | **Generated from** `catalog/index.yaml` or backend `/api/domains` | CI/build step or runtime API call | Frontend `useAdaptiveLearningApi()` |

### 3.2 Frontend Catalog Strategy (DECIDED)

The frontend `sections.ts` `ACADEMIC_SECTIONS` (22 entries) is **not** an independent source of truth. It must be derived from the canonical source:

**Option A (selected):** Frontend imports `catalog/index.yaml` at build time (or fetches `/api/domains` at runtime) and derives `ACADEMIC_SECTIONS` dynamically. The static `sections.ts` file is removed or replaced with a generated file.

**Option B (rejected):** Maintain `sections.ts` separately and sync it manually. This recreates the duplication problem TASK-01 identified.

**Option C (rejected):** Keep `sections.ts` as-is and accept divergence. This perpetuates the bug where frontend `subject_domain` string matching breaks when keys differ.

**Rationale:** Option A eliminates the duplicate catalog. The backend `/api/domains` endpoint already exists and serves `AcademicDomain` rows seeded from `domain_service.py._DOMAIN_SEEDS`. The canonical domain list lives in `academic-content/catalog/index.yaml` and is synchronized to the backend `academic_domains` table via the publishing pipeline.

### 3.3 Preventing Catalog Divergence (DECIDED)

A CI check validates that the domain key set in `academic-content/catalog/index.yaml` matches the keys in `backend/app/services/domain_service.py._DOMAIN_SEEDS` and `frontend/src/lib/sections.ts` (if retained). Any mismatch fails CI.

---

## 4. Content Studio Integration Strategy

### 4.1 Decision: Controlled Hybrid Architecture (DECIDED)

**Where content is created:**
- **Platform-curated content:** Authored as YAML/Markdown files in `academic-content/domains/<domain>/tracks/<track>/courses/<course>/...`. These are the *source files* for platform courses.
- **Instructor-created content:** Authored directly through the existing Content Studio API (`POST /courses`, `POST /courses/{id}/lessons`, `POST /courses/{id}/modules`, etc.). Stored in database tables.
- **Student-owned content:** Created via `POST /courses` with `owner_type=student`. Private by default.

**Where drafts are stored:**
- Platform-curated drafts: YAML files with `status: draft` or `status: review` in `academic-content/`. Also imported into `lesson_versions` with `state: draft`/`review` by the publishing pipeline.
- Instructor drafts: `lesson_versions` rows with `state: draft` or `review`, plus `ContentGenerationDraft` rows for AI-assisted drafts.
- Student drafts: `lesson_versions` rows with `state: draft`, owned by the student user.

**Where reviews happen:**
- Content Studio review workflow: `ContentReview` (approved | rejected | changes_requested), `ContentValidationRecord` (deterministic QA checks). Applies to both file-based and database-authored content once imported into `lesson_versions`.

**Where published content lives:**
- Published platform content: `lesson_versions` rows with `state: published`, mirrored onto the `Lesson` row for student-facing reads (existing behavior in `content.py:publish_lesson_version`).
- Published instructor/student content: Same `lesson_versions` mechanism.

**How versioning works:**
- File-based: `course.yaml` and `lesson.yaml` carry `version` (semver). Published files are never overwritten in place; new versions are new `version` entries.
- DB-based: `LessonVersion` rows are immutable snapshots. `version_label` (e.g. "v1.0") + `state`. Only one `published` version per lesson at a time; prior published versions are archived.

**How rollback works:**
- Archive the current published `LessonVersion`; promote a prior `approved` version to `published`; mirror its content onto the `Lesson` row. File-based rollback: revert to a prior `version` entry in the YAML file and re-run the pipeline.

**How conflicts between file versions and DB versions are prevented (DECIDED):**
- **The database is the runtime representation; files are the authoring source.** The pipeline is the *only* path from files to DB. Instructors and students never edit files directly for platform content; they use the Content Studio API which writes to DB.
- If an instructor edits a lesson via the API that was originally imported from a file, the DB version becomes authoritative for that lesson. The file is marked `status: superseded` in `academic-content/` to prevent re-import from overwriting the instructor's changes.
- A `source_of_truth` field on `Course` (or a separate mapping table) records whether a course's canonical source is `file` or `database`.

### 4.2 Publishing Pipeline (PROPOSED, not implemented)

1. Author creates/edits files under `academic-content/`.
2. CI validates all YAML against `catalog/schemas/*.schema.json` (required fields, ID uniqueness, referential integrity, `source_key` resolution against `academic_sources`).
3. Publishing pipeline imports validated, approved content into DB: `courses`, `modules`, `topics`, `lessons`, `learning_objectives`, `lesson_versions` (state: `approved`), `CourseSourceLink` rows.
4. Instructor approves via Content Studio (`ContentReview` = `approved`), then publishes (`LessonVersion` state → `published`, mirrors to `Lesson` row).
5. Pipeline is idempotent and additive: re-publishing updates existing rows; student progress references stable lesson IDs and is preserved.
6. Pipeline runs behind a feature flag; disabled by default until verified.

---

## 5. Content Ownership Rules

| Ownership Type | `is_platform_curated` | `owner_type` | Authoring Location | Visibility | Example |
|---------------|----------------------|--------------|-------------------|------------|---------|
| Platform-curated course | `true` | `platform` | `academic-content/` files → pipeline | Public catalog | `intro-programming` under `programming/web-frontend-development` |
| Instructor-created course | `false` | `instructor` | Content Studio API (`POST /courses`) | Public if `is_published` | Instructor-created "Advanced React" course |
| Student-owned course | `false` | `student` | Content Studio API (`POST /courses`) | Private by default | Student's personal course collection |
| Student notes/materials | N/A | `student` | `notes`, `uploaded_materials` tables | Private to student | Uploaded PDF, personal notes |

**Rule (DECIDED):** Student-owned data (progress, enrollments, notes, uploaded materials, personal courses) is never mixed with the platform's curated academic catalog. Platform-curated courses are distinguished by `is_platform_curated=true` and `owner_type=platform`.

**Rule (DECIDED):** `Course.subject_domain` (free-text `String(100)`) is kept for backward compatibility but is not used for new platform-curated courses. New courses use `track_id` (FK to new `tracks` table) and optionally `domain_key` (denormalized for discovery queries).

---

## 6. AI and Retrieval Integration

### 6.1 How AI Features Retrieve Academic Content

| AI Feature | Content Source | Source Traceability |
|------------|---------------|---------------------|
| **AI Tutor** (`/ai/tutor/ask`) | Published `lesson_versions` content + `material_chunks` (student uploads) + `source_chunks` (verified academic sources) | Citations via `[source_key]` resolved to `academic_sources`; `CourseSourceLink` bridges lesson to source |
| **RAG / Retrieval** (`ai/retrieval.py`) | `source_chunks` with embeddings (`embedding`, `embedding_model`); `material_chunks` | Chunk → page → version → source lineage preserved |
| **Adaptive Learning** (`adaptive.py`) | `Concept` → `ConceptPrerequisite` graph + `StudentConceptMastery` | Concept → LearningObjective → Lesson → Source chain preserved via mapping table |
| **Diagnostic Assessments** (`diagnostic_service.py`) | `DiagnosticQuestion` linked to `Concept` | Question → Concept → Source chain |
| **Learning Paths** (`learning_path_service.py`) | `LearningPathStep` links to `Concept`, `Subject`, `Objective`, `Lesson` | Step → content → source chain |
| **Source-Grounded Explanations** | `SourceChunk` + `SourceEvidence` | Every claim cites a `source_key`; unverified sources are never presented as authoritative |

### 6.2 Source Traceability Rule (DECIDED)

- AI must never present missing or unverified academic content as authoritative.
- Citations use `[source_key]` notation; each `source_key` must resolve to an `academic_sources` DB row.
- `AcademicSource.verification_status` is `VERIFIED` only after origin, edition, content, and license are confirmed and recorded with `notes` (`mark_verified` requires `notes`).
- Content referencing a `NEEDS_VERIFICATION` or `REJECTED` source is flagged in validation; AI responses must not cite unverified sources as factual authority.
- `content_sha256` on sources; versions/pages/chunks are immutable.

### 6.3 AI Grounding Chain (DECIDED)

```
AI Response → [source_key] citation → CourseSourceLink → AcademicSource → SourceVersion → SourcePage → SourceChunk → evidence
```

The `source_key` is the stable identifier throughout the chain. File-based `sources/<source_key>.yaml` manifests mirror the DB record for discovery but the DB is authoritative.

---

## 7. Directory Structure

```
academic-content/
├── README.md                         # Human-readable catalog overview
├── catalog/
│   ├── index.yaml                    # Master catalog: domains, tracks, courses (generated aggregate)
│   └── schemas/
│       ├── domain.schema.json        # JSON Schema for domain.yaml
│       ├── track.schema.json         # JSON Schema for track.yaml
│       ├── course.schema.json        # JSON Schema for course.yaml
│       ├── module.schema.json        # JSON Schema for module.yaml
│       ├── topic.schema.json         # JSON Schema for topic.yaml
│       ├── lesson.schema.json        # JSON Schema for lesson.yaml
│       ├── objective.schema.json     # JSON Schema for learning objectives
│       ├── assessment.schema.json    # JSON Schema for assessments
│       └── source.schema.json        # JSON Schema for academic source manifests
├── domains/
│   └── <domain-key>/                 # e.g. programming, mathematics, physics
│       ├── domain.yaml               # Domain metadata
│       ├── README.md                 # Domain overview (scope, pedagogy, sources)
│       └── tracks/
│           └── <track-slug>/         # e.g. web-frontend-development, computer-science-fundamentals
│               ├── track.yaml        # Track metadata
│               └── courses/
│                   └── <course-slug>/  # e.g. intro-programming, html-css-fundamentals
│                       ├── course.yaml       # Course metadata
│                       ├── README.md         # Course overview
│                       ├── modules/
│                       │   └── <module-slug>/
│                       │       ├── module.yaml       # Module metadata (order_index, title)
│                       │       └── topics/
│                       │           └── <topic-slug>/
│                       │               ├── topic.yaml    # Topic metadata
│                       │               └── lessons/
│                       │                   ├── lesson-01-<slug>.yaml   # Lesson metadata
│                       │                   ├── lesson-01-<slug>.en.md  # English narrative
│                       │                   ├── lesson-01-<slug>.ar.md  # Arabic narrative (optional)
│                       │                   ├── assessments/
│                       │                   │   └── assessment-01-<slug>.yaml
│                       │                   ├── exercises/
│                       │                   │   └── exercise-01-<slug>.yaml
│                       │                   ├── projects/
│                       │                   │   └── project-01-<slug>.yaml
│                       │                   └── resources/
│                       │                       └── resource-01-<slug>.yaml
│                       ├── assessments/        # Course-level assessments
│                       ├── exercises/          # Course-level exercises
│                       ├── projects/           # Course-level projects
│                       └── resources/          # Course-level resources
└── sources/
    └── <source-key>.yaml             # Manifest mirror of AcademicSource DB record
```

**Design rationale (DECIDED):**
- Every domain has an independently understandable folder (`domains/<domain-key>/` with `domain.yaml` + `README.md` + `tracks/`).
- Every course has its own directory with `course.yaml`; content is split across separate files (modules, lessons, assessments, exercises, projects, resources) rather than one giant file. This makes diffs reviewable and enables per-file validation.
- Each module has `module.yaml` with explicit `order_index`; each lesson is separately identifiable (`lesson-<NN>-<slug>.yaml` + `.md`).
- `catalog/index.yaml` is the single aggregate list consumed by discovery; `catalog/schemas/` holds JSON Schema for validation.
- `sources/` holds lightweight YAML manifests referencing verified `AcademicSource.source_key` values.

---

## 8. Data Contracts

### 8.1 Domain Metadata (`domains/<key>/domain.yaml`)

| Field | Type | Required | Example |
|-------|------|----------|---------|
| `id` | string (kebab-case) | Yes | `programming` |
| `key` | string | Yes | `programming` (matches `academic_domains.key`) |
| `label` | `{ en: string, ar: string }` | Yes | `{ en: "Programming", ar: "البرمجة" }` |
| `description` | `{ en: string, ar: string }` | Yes | `{ en: "...", ar: "..." }` |
| `language` | string | Yes | `en` |
| `status` | `active \| inactive \| planned` | Yes | `active` |
| `sources` | list of `source_key` | No | `["sicp", "think-python-2e"]` |
| `version` | semver | Yes | `1.0.0` |
| `created_at` | ISO-8601 | Yes | |
| `updated_at` | ISO-8601 | Yes | |

### 8.2 Track Metadata (`tracks/<slug>/track.yaml`)

| Field | Type | Required | Example |
|-------|------|----------|---------|
| `id` | string (kebab-case) | Yes | `web-frontend-development` |
| `key` | string | Yes | `web-frontend-development` |
| `domain_id` | string | Yes | `programming` |
| `label` | `{ en, ar }` | Yes | `{ en: "Web Frontend Development", ar: "تطوير الواجهات الأمامية" }` |
| `description` | `{ en, ar }` | Yes | |
| `order_index` | integer | Yes | 1 |
| `difficulty_level` | `beginner \| intermediate \| advanced` | Yes | `beginner` |
| `estimated_hours` | number | No | 120 |
| `prerequisites` | list of track IDs | No | `["computer-science-fundamentals"]` |
| `courses` | ordered list of course IDs | Yes | `["html-css-fundamentals", "javascript-interactive", "react-modern"]` |
| `status` | `draft \| review \| approved \| published \| archived` | Yes | `published` |
| `version` | semver | Yes | `1.0.0` |

### 8.3 Course Metadata (`courses/<slug>/course.yaml`)

| Field | Type | Required | Example |
|-------|------|----------|---------|
| `id` | string | Yes | `intro-programming` |
| `key` | string | Yes | `intro-programming` |
| `domain_id` | string | Yes | `programming` |
| `track_id` | string | Yes | `computer-science-fundamentals` |
| `title` | `{ en, ar }` | Yes | |
| `description` | `{ en, ar }` | Yes | |
| `language` | `en \| ar` | Yes | `en` |
| `difficulty_level` | `beginner \| intermediate \| advanced` | Yes | `beginner` |
| `estimated_hours` | number | Yes | 40 |
| `prerequisites` | list of course IDs | No | |
| `learning_outcomes` | list of `{ statement, bloom_level }` | Yes | |
| `modules` | ordered list of module refs | Yes | |
| `assessments` | list of assessment refs | No | |
| `sources` | list of `source_key` | No | `["sicp"]` |
| `version` | semver | Yes | `1.0.0` |
| `status` | `draft \| review \| approved \| published \| archived` | Yes | `draft` |
| `is_platform_curated` | boolean | Yes | `true` |
| `owner_type` | `platform \| student` | Yes | `platform` |
| `owner_id` | integer | Nullable for platform | `null` |
| `created_at` | ISO-8601 | Yes | |
| `updated_at` | ISO-8601 | Yes | |
| `published_at` | ISO-8601 | Nullable | |

### 8.4 Lesson Metadata (`lessons/lesson-<NN>-<slug>.yaml`)

| Field | Type | Required | Example |
|-------|------|----------|---------|
| `id` | string | Yes | `lesson-01-variables` |
| `topic_id` | string | Yes | `variables-and-types` |
| `order_index` | integer | Yes | 1 |
| `title` | `{ en, ar }` | Yes | |
| `content_file` | string (`.md` filename) | Yes | `lesson-01-variables.en.md` |
| `content_type` | string | Yes | `text` |
| `estimated_minutes` | integer | No | 15 |
| `objectives` | list of objective codes | No | `["LO-PROG-01"]` |
| `assessments` | list of assessment refs | No | |
| `sources` | list of `source_key` | No | `["sicp"]` |
| `is_published` | boolean | Yes | `false` |
| `status` | `draft \| review \| approved \| published \| archived` | Yes | `draft` |
| `version` | semver | Yes | `1.0.0` |
| `language` | `en \| ar` | Yes | `en` |
| `rtl` | boolean | No | `false` |

### 8.5 Content Validation Rules (DECIDED)

1. **Required fields:** All fields marked "Required" above must be present; missing fields fail validation.
2. **ID uniqueness:** `id` must be unique within its parent scope (course ID unique within track, lesson ID unique within topic).
3. **Ordering:** `order_index` values must be unique and contiguous (1..N) within a parent.
4. **Referential integrity:** `prerequisites` must reference existing course/track IDs; `source_key` values must resolve to `academic_sources` rows (or be flagged `NEEDS_VERIFICATION`).
5. **Citation integrity:** Any `[source_key]` in lesson Markdown content must resolve to a known `academic_sources` row.
6. **No verified-without-evidence:** `AcademicSource` cannot be `VERIFIED` without `verification_notes`.

### 8.6 Versioning Strategy (DECIDED)

- Semver on `course.yaml` and `lesson.yaml`. Patch for content changes; minor/major for structural changes.
- Published files are never overwritten in place. New versions are new `version` entries.
- `LessonVersion` rows are immutable snapshots; prior published versions are archived, not deleted.
- Student progress references stable lesson IDs and is preserved across versions.

---

## 9. Student Navigation Architecture

### 9.1 Navigation Hierarchy (DECIDED)

```
Discover → Academic Domain → Track → Course → Module → Lesson
```

Routes (aligned with `AQVERA_UX_BLUEPRINT.md`):
- `/discover` — domains + published courses (existing)
- `/learn/[domain]` — domain landing (existing)
- `/learn/[domain]/tracks/[track]` — track detail **(NEW)**
- `/courses/[id]` — course workspace (existing)
- `/courses/[id]/modules/[module]` — module detail **(NEW)**
- `/courses/[id]/modules/[module]/lessons/[lesson]` — lesson view **(NEW)**

**Rule (DECIDED):** The `academic-content/` filesystem structure is never exposed directly to students. Students see routes and database-backed content only.

### 9.2 Student Journey Access Points

| Journey Step | Access Point | Implementation |
|-------------|-------------|----------------|
| Search | `/discover` search + filters | Existing `api.listDomains()` + `api.listPublicCourses()` |
| Filtering | Domain / difficulty / status filters | Existing `EduCourseFilters` |
| Diagnostics | `/learn/[domain]/diagnostic` | Existing diagnostic session flow |
| Recommended paths | `/learn/[domain]/paths` | Existing learning path generation |
| Course details | `/courses/[id]` | Existing course workspace |
| Learning progress | `/progress`, `/my-learning` | Existing progress tracking |
| AI Tutor | `/tutor`, `/live-tutor` | Existing tutor API |
| Academic resources | Course `resources/` section | Existing `EduResourceList` |

### 9.3 UX Requirements (PROPOSED)

| Area | Requirement |
|------|-------------|
| Course discovery | Search + domain/difficulty/status filters; honest empty states |
| Domain navigation | Domain → track → course breadcrumbs; coverage badge (`ready`/`partial`/`unavailable`) |
| Course cards | Title, domain, difficulty badge, module/lesson counts, progress bar, archived badge |
| Curriculum presentation | Ordered modules → topics → lessons; owner-only edit actions |
| Breadcrumbs | Discover > Domain > Track > Course > Module > Lesson (not filesystem paths) |
| Mobile responsiveness | Breakpoints per `design-system/aqvera/MASTER.md` (360–1440px); drawer nav mobile |
| Arabic RTL / English LTR | `dir`/`lang` on `<html>`; logical CSS properties; RTL-aware icons |
| Content states | initial, loading, empty, populated, partial, success, validation error, server error, offline, disabled, unauthorized, destructive confirmation |

**Rule (DECIDED):** No new design language, colors, typography, or spacing system. All styling follows `design-system/aqvera/MASTER.md`.

---

## 10. Migration and Implementation Phases

| Phase | Description | Files/Components Affected | Breaking Changes | DB Implications | Rollback |
|-------|-------------|--------------------------|------------------|-----------------|----------|
| **1 — Directory + schemas** | Create `academic-content/{README, catalog/index.yaml, schemas/, domains/programming/...}` | None (additive) | None | None | Delete directory |
| **2 — Reconcile domain catalogs** | Unify `sections.ts`, `_DOMAIN_SEEDS`, `ACADEMIC_DOMAINS`, `ToolDomain` into canonical `catalog/index.yaml` | `domain_service.py`, `academic_registry.py`, `sections.ts`, `types.ts` | Key normalization may affect `subject_domain` string matching | None (read-only seeds) | Revert seed lists |
| **3 — Track entity** | Add `tracks` table + `courses.track_id` FK | New migration, `course.py` model, `courses.py` API | None (additive) | New table + FK column | Migration is additive; drop new table |
| **4 — Objective↔Concept mapping** | Add mapping table to join catalog and adaptive graph | New migration | None (additive) | New table | Drop mapping table |
| **5 — Publishing pipeline** | CI validation + import service + feature flag | New service, CI config | None (separate endpoint, flagged) | Additive writes to existing tables | Disable feature flag |
| **6 — Frontend routes** | Track/course/module/lesson detail pages | New pages/components | None | None | Remove routes |

**Migration principles (DECIDED):**
- Incremental: each phase is independently deployable and reversible.
- Additive only: no existing table, column, or row is modified or dropped.
- No legacy code is deleted until its replacement is verified.
- Architectural reorganization is not mixed with unrelated feature development.

---

## 11. Risks and Mitigation

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R1 | Domain catalogs drift again after reconciliation | Medium | High | CI check asserts key consistency across `catalog/index.yaml`, `_DOMAIN_SEEDS`, `ACADEMIC_DOMAINS`, `sections.ts` |
| R2 | Publishing pipeline imports bad/partial curriculum | Low | High | Idempotent additive import, dry-run mode, feature flag, schema validation before import |
| R3 | Student progress references lesson IDs that change | Low | High | Stable lesson IDs; import never renames existing DB rows |
| R4 | Frontend `subject_domain` string filter breaks on key normalization | Medium | Medium | Replace free-text filter with domain-key FK; keep backward-compatible fallback during transition |
| R5 | Content marked "verified" without evidence | Low | Critical | `mark_verified` requires `notes`; CI asserts no source is `VERIFIED` without `verification_notes` |
| R6 | AI agent treats planned features as implemented | Medium | High | `FEATURE_REGISTRY.md` status checks; document marks everything PROPOSED unless implemented |
| R7 | Duplicate abstractions (track vs module vs course confusion) | Medium | Medium | Clear entity-responsibility table (Section 2); contribution guidelines |

---

## 12. Testing and Validation Strategy

### 12.1 Schema Validation (Unit)

Every YAML metadata file under `academic-content/` validates against `catalog/schemas/<entity>.schema.json`. CI gate; fail on invalid example files.

### 12.2 Domain-Catalog Consistency (Integration)

Test asserts the canonical domain key set is identical across `catalog/index.yaml`, `domain_service.py._DOMAIN_SEEDS`, `academic_registry.py.ACADEMIC_DOMAINS`, and `sections.ts` (if retained).

### 12.3 Referential Integrity (Unit)

- `course.yaml` `prerequisites` reference existing course IDs.
- `module.yaml`/`topic.yaml`/`lesson.yaml` `order_index` values are unique and contiguous within parent.
- `source_key` values resolve to `academic_sources` rows (or are flagged `NEEDS_VERIFICATION`).

### 12.4 Source Verification Evidence (Unit)

No `AcademicSource` row is `VERIFIED` without `verification_notes`. Mirrors `mark_verified` contract.

### 12.5 Compatibility (Integration)

Existing backend test suite (`pytest`) unchanged and still passes; no existing table/column modified; student progress, enrollments, attempts untouched.

### 12.6 AI-Agent Readability (Review)

Agent can locate domain/track/course/lesson/schema/validation/publish/consumer answers from the contribution guidelines without executing code.

---

## 13. Architecture Decision Records (ADRs)

| ADR ID | Decision | Status | Alternatives Considered | Reason for Selection | Evidence from Codebase | Consequences |
|--------|----------|--------|------------------------|---------------------|----------------------|--------------|
| ADR-01 | Domain → Track → Course → Module → Topic → Lesson hierarchy with Concept/Objective/Assessment/Source as cross-linked nodes | DECIDED | Forced single linear tree; completely flat graph | Preserves existing `courses → modules → topics → lessons` tree while allowing Concepts/Objectives/Assessments to be reused across courses via mapping tables | `course.py`, `study.py`, `adaptive_learning.py` existing models | Two tables needed (`tracks`, objective↔concept mapping); more complex queries but correct semantics |
| ADR-02 | `academic-content/` YAML files as canonical source for curated platform content | PROPOSED | Database-only authoring; pure file-based runtime | Files are human-editable, diff-reviewable, AI-agent readable; DB remains runtime representation via pipeline | `content.py` LessonVersion workflow already exists; no file-based content exists yet | Publishing pipeline required; files not read at runtime |
| ADR-03 | Controlled hybrid: file-based for platform-curated, DB-based for instructor/student | DECIDED | All-file-based; all-DB-based | Platform content needs review pipeline; instructor/student content needs fast creation; both use same `lesson_versions` workflow | `content.py` Content Studio supports both draft and published states | Two authoring paths; potential conflict resolved by `source_of_truth` field |
| ADR-04 | Frontend catalog generated from `catalog/index.yaml` or `/api/domains` | PROPOSED | Maintain `sections.ts` separately; accept divergence | Eliminates duplicate catalog identified in TASK-01 | `frontend/src/lib/sections.ts` (22 entries) vs `domain_service.py._DOMAIN_SEEDS` (21) vs `academic_registry.py.ACADEMIC_DOMAINS` (12) | `sections.ts` must be regenerated or replaced; frontend build step needed |
| ADR-05 | `LessonVersion` is the single publishing authority for both file-based and DB content | DECIDED | Separate publishing workflows for file vs DB content | Existing `content.py` workflow (draft/review/approved/published/archived) is already operational and tested | `content.py:publish_lesson_version`, `ContentReview`, `ContentValidationRecord` | All content flows through same pipeline; no competing authorities |
| ADR-06 | `track_id` FK added to `courses`; `subject_domain` kept for backward compat | PROPOSED | Replace `subject_domain` immediately; add `domain_key` denormalization | Minimal disruption; existing courses keep working; new platform courses use `track_id` | `course.py:36` `subject_domain` is free-text `String(100)` with no FK | Migration needed; frontend filter must be updated to use FK |
| ADR-07 | YAML + Markdown + JSON Schema for content authoring | DECIDED | JSON only; Markdown frontmatter only; TOML | YAML is human-editable and comment-friendly; JSON Schema provides deterministic validation without new dependencies | `requirements.txt` has no YAML parser (PyYAML not listed) — must be added or stdlib alternative used | PyYAML dependency needed; or use `toml` (stdlib in 3.11+) or JSON with comments stripped |
| ADR-08 | Bilingual metadata (`en`/`ar` language maps); Arabic narrative files side-by-side | PROPOSED | English-only; separate `ar/` directory | Supports AQVERA's Arabic/English requirement without duplicating directory structure | `DECISION_LOG.md` FD-7: API identifiers remain English only | More complex metadata files; RTL CSS needed for Arabic |
| ADR-09 | No runtime dependencies beyond existing stack | DECIDED | Add new validation library; add new ORM | Minimizes dependency surface; uses existing Pydantic/JSONSchema patterns | `requirements.txt` lists fastapi, sqlalchemy, pydantic, pytest only | PyYAML not in requirements; must be added or avoided |
| ADR-10 | Student-owned data never mixed with curated catalog | DECIDED | Single `courses` table with type discriminator only | Clear separation prevents accidental exposure of student data in public catalog | `Course.owner_id`, `Course.is_published`, `Course.is_archived` already exist | `is_platform_curated` and `owner_type` fields needed |

### ADR Dependency Note (DECIDED)

ADR-01 through ADR-05 are foundational and must be decided before implementation. ADR-06 through ADR-10 are detailed design decisions that can be refined during implementation but should not contradict the foundational decisions.

---

## 14. Remaining Assumptions and Unresolved Decisions

| ID | Decision | Status | What's Needed to Resolve |
|----|----------|--------|-------------------------|
| U-1 | Canonical domain key set (which key wins for each domain) | OPEN | User input on preferred keys (e.g. `statistics` vs `probability_statistics`, `linguistics` vs `linguistics_language_sciences`) |
| U-2 | `tracks` table schema and `courses.track_id` migration | OPEN | Depends on PostgreSQL provisioning decision; schema design needed |
| U-3 | Objective ↔ Concept mapping table design | OPEN | Needs to join Content Studio objectives with adaptive concepts without circular deps |
| U-4 | Publishing pipeline implementation (import service + CI gate + feature flag) | OPEN | Not implemented; design only in this document |
| U-5 | Frontend routes for track/module/lesson detail | OPEN | UI design per `MASTER.md` and `UI_STATE_MATRIX.md`; not implemented |
| U-6 | Bilingual content fallbacks (Arabic missing → English fallback) | OPEN | Needs i18n strategy (`translations.ts` exists for UI; content-level fallback TBD) |
| U-7 | Whether `catalog/index.yaml` is consumed at runtime by backend or only at publish time | PROPOSED | Publish-time only recommended; runtime reads DB |
| U-8 | PyYAML dependency or stdlib alternative for YAML parsing | OPEN | `requirements.txt` does not list PyYAML; must be added or use alternative |
| U-9 | Primary key convention divergence (UUID in docs vs Integer in code) | DEFERRED | Documented in TASK-01; out of scope for this content architecture |

---

## 15. Conclusion

This document finalizes the academic content architecture for AQVERA. It:

1. **Defines a coherent entity model** with Domain → Track → Course → Module → Topic → Lesson as the catalog tree, and Concepts/Objectives/Assessments/Sources as cross-linked nodes (not forced into a linear tree).
2. **Establishes a single source of truth**: `academic-content/` YAML files for curated platform content; `academic_sources` DB table for verified references; database for student-owned content.
3. **Integrates with Content Studio**: file-based authoring for platform content, DB-based for instructor/student content, both publishing through the same `lesson_versions` workflow.
4. **Separates content ownership**: platform-curated (`is_platform_curated=true`), instructor-created, and student-owned content are clearly distinguished.
5. **Supports AI and retrieval**: source-grounded explanations via `CourseSourceLink`, adaptive learning via the `Concept` → `ConceptPrerequisite` graph, with strict source traceability rules.
6. **Provides a practical directory structure** with Programming as a concrete example, scalable to all domains.
7. **Defines student navigation**: Discover → Domain → Track → Course → Module → Lesson, never exposing the filesystem to students.
8. **Provides an incremental, additive migration plan** with rollback at every phase.
9. **Documents all decisions as ADRs** with alternatives considered, reasoning, codebase evidence, and consequences.

**No application code, database models, migrations, APIs, or frontend components were modified.** This document is an implementation-ready specification awaiting architecture review and explicit implementation tasks.

---

**Next step:** Submit for architecture review. Upon approval, proceed with Phase 1 (directory + schemas) and Phase 2 (domain catalog reconciliation) as independent engineering tasks.