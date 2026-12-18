# AQVERA — Programming Student Learning Experience & AI Integration

## Overview

This document describes the Programming domain content architecture for AQVERA's educational platform. It covers the complete student journey from domain discovery through lesson completion, including AI-powered tutoring integration.

## Directory Structure

```
academic-content/
├── README.md
├── catalog/
│   ├── index.yaml
#       └── schemas/
#           ├── domain.schema.json
#       ├── track.schema.json
#       ├── course.schema.json
#       ├── module.schema.json
#       ├── topic.schema.json
#       ├── lesson.schema.json
#       ├── objective.schema.json
#       ├── assessment.schema.json
#       └── source.schema.json
├── domains/
#     └── programming/
#         ├── domain.yaml
#         ├── README.md
#         └── tracks/
#             └── <track-slug>/
#                 ├── track.yaml
#                 └── courses/
#                     └── <course-slug>/
#                         ├── course.yaml
#                       ├── README.md
#                       ├── modules/
#                       │   └── <module-slug>/
#                       │           ├── module.yaml
#                       │           └── topics/
#                       │               └── <topic-slug>/
#                       │                   ├── topic.yaml
#                       │                   └── lessons/
#                       │                   ├── lesson-01-<slug>.yaml
#                       │                   ├── lesson-01-<slug>.en.md
#                       │                   ├── lesson-01-<slug>.ar.md
#                       │                   ├── assessments/
#                       │                   │   └── assessment-01-<slug>.yaml
#                       │                   ├── exercises/
#                       │                   │   └── exercise-01-<slug>.yaml
#                       │                   ├── projects/
#                       │                   │   └── project-01-<slug>.yaml
#                       │                   └── resources/
#                       │                           └── resource-01-<slug>.yaml
#                       ├── assessments/
#                       │   └── assessment-01-<slug>.yaml
#                       ├── exercises/
#                       │   └── exercise-01-<slug>.yaml
#                       ├── projects/
#                       │   └── project-01-<slug>.yaml
#                       └── resources/
#                           └── resource-01-<slug>.yaml
# └── sources/
#     └── <source-key>.yaml
```

## Student Navigation Hierarchy

### Discover → Domain → Track → Course → Module → Lesson

Students navigate through a clean hierarchy:

1. **Discover** (`/discover`) - Browse all academic domains
2. **Domain** (`/learn/[domain]`) - Domain landing page with tracks
3. **Track** (`/learn/[domain]/tracks/[track]`) - Track details with courses
4. **Course** (`/courses/[id]`) - Course details with modules/topics/lessons
5. **Module** (`/courses/[id]/modules/[module]`) - Module details with topics
6. **Lesson** (`/courses/[id]/lessons/[lessonId]`) - Lesson content with AI tutor

### Route Mapping

| Route | Purpose |
|-------|---------|
| `/discover` | Domain discovery with catalog |
| `/learn/[domain]` | Domain landing page with tracks |
| `/learn/[domain]/tracks/[track]` | Track detail with courses |
| `/courses/[id]` | Course details with syllabus |
| `/courses/[id]/lessons/[lessonId]` | Lesson view with AI tutor |

## Backend API Integration

The frontend communicates with the backend through `frontend/src/lib/api.ts`:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/domains` | GET | List all academic domains |
| `/api/domains/{key}` | GET | Get domain details |
| `/api/domains/{key}/tracks` | GET | List tracks in a domain |
| `/api/domains/{domain_key}/tracks/{track_key}` | GET | Get specific track |
| `/api/courses/domains/{domain_key}/courses` | GET | List courses by domain |
| `/api/courses/tracks/{domain_key}/{track_key}/courses` | GET | List courses by track |
| `/api/courses/{course_id}` | GET | Get course details |
| `/api/courses/{id}/lessons/{lessonId}` | GET | Get lesson details |
| `/api/tutor/ask` | POST | AI tutor query |

## File Formats

### YAML Metadata Format

All metadata files use YAML with language-mapped fields for bilingual support:

```yaml
id: lesson-01-variables
topic_id: variables-and-types
order_index: 1
title:
  en: "Variables and Data Types"
  ar: "المتغيرات وأنواع البيانات"
content_file: lesson-01-variables.en.md
content_type: text
estimated_minutes: 15
objectives:
  - LO-PROG-01
assessments:
  - id: assessment-01-quiz
sources:
  - crowell-mechanics
is_published: true
status: published
version: "1.0.0"
language: en
rtl: false
```

### Narrative Content (Markdown)

Lesson content is stored in Markdown files alongside their YAML metadata:

```markdown
# Variables and Data Types

## Overview

In programming, variables are containers for storing data values...

## Variables

Variables are named containers that store data values...
```

### Naming Conventions

| Element | Pattern | Example |
|---------|---------|---------|
| Domain | `kebab-case` | `programming` |
| Track | `kebab-case` | `web-frontend-development` |
| Course | `kebab-case` | `html-css-fundamentals` |
| Module | `kebab-case` | `html-basics` |
| Topic | `kebab-case` | `html-elements` |
| Lesson | `lesson-XX-<slug>.yaml` | `lesson-01-variables.yaml` |
| Lesson content | `lesson-XX-<slug>.en.md` / `.ar.md` | `lesson-01-variables.en.md` |
| Assessment | `assessment-XX-<slug>.yaml` | `assessment-01-quiz.yaml` |
| Exercise | `exercise-XX-<slug>.yaml\|md` | `exercise-01-loops.md` |
| Project | `project-XX-<slug>.yaml\|md` | `project-01-portfolio.md` |
| Resource | `resource-XX-<slug>.yaml\|md\|pdf` | `resource-01-spec.pdf` |

## Content Standards

### Required Metadata Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Stable identifier |
| `key` | string | Yes | Stable key |
| `label` | `{en, ar}` map | Yes | Bilingual title |
| `description` | `{en, ar}` map | Yes | Bilingual description |
| `order_index` | integer | Yes | Order within parent |
| `version` | semver | Yes | Semantic version |
| `status` | `draft\|review\|approved\|published\|archived` | Yes | Publication status |
| `language` | `en\|ar` | Yes | Primary language |
| `rtl` | boolean | No | Right-to-left language flag |

### Content States

| Status | Description |
|--------|-------------|
| `draft` | Under development |
| `review` | Under academic review |
| `approved` | Approved for publication |
| `published` | Visible to students |
| `archived` | No longer visible |

## AI Integration

### AI Tutor Integration

The lesson page integrates with the AI Tutor system:

```
<AI Tutor Context>
- Domain: programming
- Track: track key (if selected)
- Course: course ID
- Lesson: lesson ID
- Topic: topic ID
- Learning Objective: objective code
- Difficulty: beginner/intermediate/advanced
- Student level: current mastery level
</AI Tutor Context>
```

### AI Context Builder

The AI context builder gathers:

- Domain information
- Track information
- Course details
- Lesson content
- Student progress
- Prerequisite knowledge
- Learning objectives

## Contribution Guidelines

### Adding a New Domain

1. Create `academic-content/domains/<domain-key>/` directory
2. Create `domain.yaml` with domain metadata
3. Add domain to `catalog/index.yaml`
4. Add domain to backend catalog

### Adding a New Track

1. Create `academic-content/domains/<domain-key>/tracks/<track-slug>/` directory
2. Create `track.yaml` with track metadata
3. Add track to domain's track list

### Adding a New Course

1. Create `courses/<course-slug>/course.yaml` under track
2. Create modules with `module.yaml`
3. Create topics with `topic.yaml`
4. Create lessons with `lesson-XX-<slug>.yaml` and `.md`

### Adding a New Lesson

1. Create `lesson-XX-<slug>.yaml` metadata file
2. Create `lesson-XX-<slug>.en.md` narrative content
3. Create `lesson-XX-<slug>.ar.md` Arabic translation (if applicable)
4. Link lesson to topic

## Testing Strategy

### Schema Validation

All YAML metadata files must validate against JSON Schema schemas.

### Content Validation

- Required fields present
- Order indices unique and contiguous
- Prerequisites reference existing courses/modules/lessons
- Source keys resolve to verified sources

### Frontend Tests

- Component rendering
- Navigation between levels
- Loading states
- Empty states
- Error handling

## Risk Register

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R1 | Domain catalogs drift | Medium | High | Single catalog/index.yaml as canonical |
| R2 | Bad curriculum imported | Low | High | Schema validation + pipeline validation |
| R3 | Lesson ID changes break progress | Low | High | Stable lesson IDs; never rename |
| R4 | Frontend filter breaks | Medium | Medium | Use domain_key FK |
| R5 | Content marked verified without evidence | Low | Critical | `mark_verified` requires notes |

## Open Decisions

| # | Decision | Status |
|---|----------|--------|
| O1 | Canonical domain key set | OPEN |
| O2 | Track table schema | OPEN |
| O3 | Objective↔Concept mapping | OPEN |
| O4 | Publishing pipeline | OPEN |
| O5 | Frontend track/course/module/lesson routes | OPEN |
| O6 | Bilingual fallbacks | OPEN |
| O7 | Runtime vs publish-time catalog | PROPOSED |
| O8 | PyYAML dependency vs stdlib | OPEN |

## Conclusion

This document defines the academic content architecture for AQVERA's Programming domain. It provides:

- Clean 10-level educational hierarchy
- Additive `academic-content/` directory structure
- YAML/Markdown/JSON Schema standards
- Single source of truth strategy
- Frontend navigation and UX requirements
- AI agent contribution guidelines
- Six-stage migration plan
- Risk register
- Testing strategy

All decisions are marked as DECIDED/PROPOSED/OPEN/DEFERRED. No implementation has been done yet - this is an implementation-ready specification.