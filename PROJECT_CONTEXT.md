# PROJECT_CONTEXT.md

# AQVERA — Project Context

## Repository State

- **Path (development machine):** `D:\AQVERA`
- **Git:** initialized, branch `main`
- **Public repository:** https://github.com/khalid8923/aqvera-platform
- **Phase:** Phase 2 — core academic workflow implemented, advanced capabilities planned
- **Application code:** present (`backend/`, `frontend/`, `ai/`)
- **Documentation:** present (`docs/`, `design-system/`, `artifacts/`)

## Project Origin

AQVERA began as a greenfield specification for an AI-powered academic learning platform. It has since progressed from documentation into a working implementation of the core student journey.

## Key Constraints

1. **Modular monolith** is the architectural direction unless a strong technical reason exists otherwise.
2. **Solo-developer suitability** is a stated evaluation criterion.
3. **Private operation** — not a public SaaS initially.
4. **No single AI provider dependency** — a provider abstraction layer is required.
5. **Teaching methodology must be versioned, testable, and provider-independent.**
6. **AI never independently assigns mastery or rewrites the learner model.**

## Implementation Snapshot

Implemented and tested: authentication and authorization, courses and topics, material
upload/extraction/chunking/search, background processing jobs, notes and notebooks,
flashcards with SM-2 scheduling, assessments with deterministic grading, topic mastery.

Partially implemented: source-grounded tutoring (retrieval + mock provider; no live key),
citation rendering, frontend search and review UIs, multi-provider routing.

Planned: semantic/vector retrieval, multimodal teaching, diagnostic assessment,
AI content generation with academic review, PostgreSQL/Redis/S3 production stack,
full domain-specific curricula, complete WCAG 2.2 AA compliance.

The authoritative per-feature status lives in
`artifacts/full-transformation/FEATURE_REGISTRY.md`.

## Unresolved Questions Requiring User Input

- Preferred AI provider(s) for the first live deployment.
- Initial academic pilot domain (recommended: Computer Science → AI & Data Science → Machine Learning).
- Database hosting (local PostgreSQL vs. managed) — deferred to the deployment phase.
- Licensing and contribution policy for the public repository.

## Relationship to Other Documents

- `DECISION_LOG.md` records major technical decisions with status (DECIDED/PROPOSED/OPEN/DEFERRED).
- `docs/engineering/TECHNOLOGY_DECISIONS.md` evaluates the candidate stack.
- `docs/engineering/IMPLEMENTATION_ROADMAP.md` defines phases A–F.
- `docs/engineering/KNOWN_LIMITATIONS.md` lists known gaps.
- `AGENTS.md` defines agent workflow rules and conventions.
