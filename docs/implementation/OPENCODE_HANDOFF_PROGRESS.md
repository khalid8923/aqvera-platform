# OpenCode Handoff Progress — Chat Reliability and 240 Deterministic Tools

Status: **IN PROGRESS / tool-level verification complete, product acceptance pending owner review**
Date: 2026-12-08
Branch: `release/15-user-launch` (no commits made; existing uncommitted work preserved)

This document records what was inspected, changed, executed, and verified in this
continuation. It deliberately separates implemented behavior, tested behavior,
environment-blocked behavior, and work that remains open.

---

## 1. Starting point and constraints

- The repository already contained substantial uncommitted work from a previous
  agent. Nothing was reset, cleaned, stashed, or discarded.
- Work was performed directly in `D:\AQVERA`.
- No commit was created.
- Docker is not running in this environment. Student code is therefore **not**
  executed on the host; sandbox-only tools report `unavailable` with a reason.
- AI providers are zero-cost/free-tier only. Existing credentials were not read,
  printed, or committed. Whether a provider answers depends on its live quota and
  availability, so no test asserts that an external model must succeed.

---

## 2. Chat workflow defects addressed

The chat surface was rewritten around a single persistence path:

| Defect | Change | Verified by |
|---|---|---|
| Text-only send worked inconsistently | Draft chat persists the user message once through `POST /conversations/{id}/messages`, then asks the tutor | Playwright `academic-experience.spec.ts` text flow |
| Attachment-only message was rejected or lost | `MessageCreate` accepts attachment metadata; empty content is allowed only when attachments exist; the composer validates upload status before sending | `backend/tests/test_chat_messages.py::test_attachment_only_message_is_persisted_once` |
| Mixed text + attachment duplicated or dropped the attachment | Attachments are stored as JSON on the same message row and returned by message reads; `material_ids` are forwarded to tutor retrieval | Same test (mixed-message case) |
| Assistant text duplicated on send | The assistant row is created only by `/ai/tutor/ask`; the user row only by the conversations endpoint | Backend service/API tests and Playwright exactly-once check |
| Refresh lost the conversation after an AI failure | The draft URL is replaced with `/chat/{id}` as soon as the user message is persisted, even when the tutor request fails | `academic-experience.spec.ts` reload assertion |
| Edit/resend left stale later turns | `DELETE /conversations/{id}/messages/{id}/following` truncates later turns; the edited user message is preserved | `test_chat_messages.py::test_edit_and_resend_truncates_following_messages` |
| Regenerate appended a second answer | `POST /ai/tutor/regenerate` regenerates, truncates later turns only after success, and updates the existing assistant row in place | `test_chat_messages.py::test_regenerate_replaces_assistant_message_in_place` |
| Failure could destroy an existing answer | Regeneration is attempted before truncation; provider-unavailable leaves the existing conversation intact | `test_chat_messages.py::test_regenerate_without_provider_leaves_conversation_intact` |
| Stop button was cosmetic | Requests use an `AbortController`; stopping aborts the in-flight request and leaves saved messages intact | Manual flow plus code inspection; no deterministic external-provider E2E |
| Users could post assistant messages via the message endpoint | The endpoint rejects any role other than `user` (422) | `test_chat_messages.py::test_message_creation_rejects_assistant_role_and_empty_payloads` |
| Conversation history trusted client ownership | Every message route resolves the conversation by owner id and returns 404 otherwise | `test_chat_messages.py::test_message_routes_enforce_conversation_ownership` |

The assistant failure copy is explicit: `"The AI tutor could not answer. Your
message was saved."` It does not pretend an answer exists.

---

## 3. Deterministic academic tools

### 3.1 Registry

- Location: `backend/app/tools/`
- Six domains: programming, statistics, mathematics, physics, chemistry, biology.
- 40 tools per domain: 20 Core, 10 Advanced, 10 Expert.
- 240 unique stable IDs, namespaced by `prog-`, `stat-`, `math-`, `phys-`,
  `chem-`, `bio-`.
- Every tool declares input fields (type, default, constraints), output shape,
  category, difficulty, and whether it requires a sandbox.
- Results include `summary`, `formula`, `steps`, `table`, `data`, `assumptions`,
  `warnings`, and execution timing where applicable.

### 3.2 Execution model

- Numerical work uses deterministic Python/SymPy/NumPy/SciPy implementations,
  not an LLM.
- Invalid input raises a typed `ToolInputError` and is returned as
  `status = "error"` with a readable message.
- Sandboxed tools (`prog-python-execute`, `prog-javascript-execute`,
  `prog-python-unit-test`) return `status = "unavailable"` and an explicit reason
  when Docker is absent. There is no host execution fallback.
- Simplified models (VSEPR, crystal field, Hückel, DNA melting, hydropathy
  predictions, clinical estimates) state their assumptions and limitations in
  the result.

### 3.3 API

- `GET /tools/catalog` — public catalog with `domain`, `level`, and `query`
  filters.
- `POST /tools/execute` — authenticated execution; optional `conversation_id`.
- `GET /tools/results?conversation_id=...` — owner-scoped saved results.
- Results persist to `tool_results` only when a conversation is supplied and is
  owned by the caller.

### 3.4 Verification split

- 237 tools executed successfully with documented default inputs (or a supplied
  code sample for static programming tools).
- 3 tools returned `unavailable` because they require Docker.
- 0 tools returned an unexpected error in the final smoke/parameterized run.
- Representative exact values are pinned in every domain by
  `backend/tests/test_tool_execution.py`.
- Per-tool evidence is recorded in
  `docs/implementation/AQVERA_240_TOOLS_ACCEPTANCE_MATRIX.md`.

---

## 4. Frontend integration

- `frontend/src/components/ToolLauncher.tsx`
  - `ToolBrowser`: search, domain filter, level filter, Core/Advanced/Expert
    grouping, per-tool form generation, validation, run/reset controls,
    conversation selector, success/error/unavailable states, and full result
    rendering.
  - `ToolLauncher`: reusable dialog (`size="xl"`) used from chat.
  - `ToolResultsPanel`: owner-scoped saved results for a conversation.
- `frontend/src/app/tools/page.tsx`: authenticated academic-tools workspace.
- `frontend/src/components/Navigation.tsx`: `Academic Tools` entry in the Study
  group and static breadcrumb label.
- `frontend/src/app/chat/[id]/page.tsx`: per-conversation Tools launcher and
  saved-results panel; executions refresh the panel.
- `frontend/src/components/Dialog.tsx`: added the `xl` size.
- `frontend/src/lib/types.ts`: catalog, field, output, result, and domain types.
- Design language: existing AQVERA palette and components only (white/blue
  surfaces, orange for warnings and expert accents), shared `Field`, `Button`,
  `Badge`, `Alert`, `EmptyState`, and skeleton components. No new colors or
  typography were introduced.
- Accessibility: labeled inputs, error associations through `Field`, keyboard
  focus rings, `aria-live` result region, and semantic tables/lists.

Screenshots captured by the audit run:

- `artifacts/ux-audit/academic-tools-desktop.png`
- `artifacts/ux-audit/academic-tools-tablet.png`
- `artifacts/ux-audit/academic-tools-mobile.png`

---

## 5. Verification evidence

All commands below were run from the repository root unless stated otherwise.

### Backend

```text
cd backend
python -m pytest tests/test_tool_execution.py -q
# 247 passed

python -m pytest tests/test_chat_messages.py -q
# 6 passed

python -m pytest tests/test_tools.py -q
# 6 passed

python -m pytest -q
# 334 passed, 39 warnings
```

The 39 warnings are existing Pydantic v2 deprecation warnings about class-based
`Config`; they do not fail the suite.

### AI subsystem

```text
cd ai
python -m pytest -q
# 54 passed, 1 warning
```

### Frontend

```text
cd frontend
npx tsc --noEmit
# clean

npx eslint .
# clean

npm run build
# compiled successfully; /tools route generated

npx playwright test --project=chromium
# 30 passed, 1 skipped

npx playwright test tests/tools-workbench.spec.ts
# 3 passed (chromium, mobile-chrome, tablet-chrome)
```

The skipped test is `tests/diagnostic-wait.spec.ts`, a diagnostic probe pointed at
a retired external Cloudflare tunnel. It is not an AQVERA assertion and was
marked skipped with a reason rather than silently deleted.

The accessibility audit (`tests/ux-accessibility.spec.ts`) runs axe-core with
`wcag2a`, `wcag2aa`, `wcag21aa`, and `wcag22aa` tags across 18 authenticated and
public pages, including `/tools`. It reported no critical or serious violations
in the final run.

### New E2E coverage

`frontend/tests/tools-workbench.spec.ts` verifies:

1. `/tools` loads for an authenticated learner.
2. Domain and level filters reduce the catalog.
3. A chemistry tool runs standalone and renders its result.
4. A conversation can be created through the real API.
5. The chat Tools dialog runs a mathematics tool and persists the result.
6. The saved-results panel shows the result after closing the dialog.

`frontend/tests/academic-experience.spec.ts` verifies that a sent chat message
appears once and still appears exactly once after a full page reload.

---

## 6. What was not verified, and why

- **External AI answer quality** — depends on a live free-tier provider and
  quota. The failure path is verified; a successful live answer is not asserted.
- **Docker code execution** — the daemon is unavailable. The three sandbox tools
  correctly report unavailable; no host fallback exists.
- **Semantic retrieval quality** — retrieval/grounding code is connected, but no
  benchmark of embedding quality was run.
- **Production deployment** — no production infrastructure was provisioned.
- **Visual pixel diffing** — screenshots were captured, but no baseline diff
  threshold is enforced.
- **Mobile/tablet functional suites** — the tools E2E spec passed on all three
  Playwright projects; the full functional suite was run on desktop Chromium
  only in this continuation.

These limitations are intentional and visible; they are not counted as passed.

---

## 7. Files added or changed in this continuation

Backend:

- `backend/app/tools/` (framework and six domain modules)
- `backend/app/api/tools.py`
- `backend/app/services/tools.py`
- `backend/app/schemas/tool.py`
- `backend/app/models/tool.py`
- `backend/migrations/versions/d4e5f6a7b8c9_tool_results_table.py`
- `backend/migrations/versions/e5f6a7b8c9d0_message_attachments.py`
- `backend/tests/test_tools.py`
- `backend/tests/test_tool_execution.py`
- `backend/tests/test_chat_messages.py`
- chat/tutor/runtime changes described above

Frontend:

- `frontend/src/components/ToolLauncher.tsx`
- `frontend/src/app/tools/page.tsx`
- `frontend/src/components/Navigation.tsx`
- `frontend/src/app/chat/[id]/page.tsx`
- `frontend/src/components/ConversationComposer.tsx`
- `frontend/src/components/AiPanel.tsx`
- `frontend/src/components/Dialog.tsx`
- `frontend/src/lib/types.ts`
- `frontend/tests/tools-workbench.spec.ts`
- chat and audit test updates described above

Documentation:

- `docs/implementation/AQVERA_240_TOOLS_ACCEPTANCE_MATRIX.md`
- `docs/implementation/OPENCODE_HANDOFF_PROGRESS.md` (this file)
- `DECISION_LOG.md` (new entries)

---

## 8. Remaining work before a 240/240 product acceptance claim

1. Owner review of the generated acceptance matrix and the simplified-model
   warnings.
2. Docker sandbox provisioning and verification of the three execution tools.
3. A live-provider E2E that is allowed to skip when quota is exhausted, while
   still asserting the honest unavailable path.
4. Full functional Playwright run on mobile and tablet projects (tools already
   pass on all three projects).
5. Product sign-off on UX copy, tool naming, and which advanced/simplified
   models meet the intended academic standard.

Until those are complete, the correct statement is: **240 deterministic tools
are implemented and individually verified; 237 execute successfully in this
environment and 3 are correctly unavailable without Docker.**
