# AQVERA — Remaining Blockers

**Date:** 2026-12-10
**Purpose:** Prioritized blocker list with evidence and exact remediation required before a real-student trial can be cleared (GO).

A high overall score must never override a critical security or privacy failure.

---

## Blocker B-1: Real API credentials in untracked local `.env` (SECURITY — CRITICAL)

**Evidence:** `backend/.env` (untracked, local only) contains real provider API keys — Gemini (4), Groq (2), OpenRouter (4), ElevenLabs (2), Cartesia (2), Deepgram (2), and an unidentified provider key. Verified by reading the file; values not disclosed in this report.

**Why it blocks:** Credentials on disk may be compromised; using them in a trial would consume the owner's credits and could expose keys. The deliverable repo must not depend on operator secrets.

**Remediation required (repository owner):**
1. Rotate every provider API key in `backend/.env` (or remove them so AI degrades to the honest unavailable state).
2. Confirm rotation status of any previously used credentials.
3. Do not commit `.env`.

**Owner action required.** Cannot proceed to an uncontrolled trial without this.

---

## Blocker B-2: Sensitive user data in Git history (SECURITY — CRITICAL)

**Evidence:** Commit `09a6acd` / `a6e88db` contained or removed `aqvera.db.bak` (400 user records) and `aqvera.db` (3,688 users). Sensitive data remains recoverable from prior commit `09a6acd`. Confirmed via `git log --all`; not pushed.

**Why it blocks:** Historical exposure of real user PII. History cleanup requires force-push / history rewrite, which requires explicit repository-owner authorization (blocked by mission rules).

**Remediation required (repository owner):**
1. Authorize and perform Git history rewrite (e.g., `git filter-repo` / BFG) to remove sensitive blobs from all history.
2. Force-push (authorized).
3. Rotate any credentials that were ever in history.

**Blocked pending owner authorization.** Mission rules prohibit force-push / history rewrite without explicit approval.

---

## Blocker B-3: WCAG 2.2 AA color-contrast violations (ACCESSIBILITY — CRITICAL for trial)

**Evidence:** `tests/ux-accessibility.spec.ts` (axe-core) — 24 `color-contrast` violations on landing page (`.text-[10px]`, `.text-[11px]`, `.text-xs`). Test fails. WCAG 2.2 AA not met.

**Why it blocks:** Real barrier for students with low vision; not suitable for an inclusive real-student trial.

**Remediation required:**
1. Increase contrast ratios on small text elements to ≥ 4.5:1 (landing page first, then audit all pages).
2. Re-run axe-core; target zero critical/serious violations.
3. Manual keyboard + screen-reader spot checks.

**Developer action required.** Fix before trial.

---

## Blocker B-4: Production infrastructure not implemented (OPERATIONS — HIGH)

**Evidence:**
- Dev database: SQLite (`backend/aqvera.db` / demo.db). PostgreSQL/Supabase documented in `.env.example` but not implemented.
- No automated database backups (only manual SQLite file copy verified).
- No monitoring, structured logs, or error tracking.
- No account deletion endpoint / data-erasure workflow.
- Rate limiting is in-memory only and disabled outside production (not Redis); not safe for multi-instance production.

**Why it blocks:** A real-student trial needs durable, recoverable, observable infrastructure and account deletion (privacy).

**Remediation required:**
1. Migrate to PostgreSQL/Supabase (documented connection pattern).
2. Implement automated backups + test restoration.
3. Add monitoring / structured logs / error tracking.
4. Implement account deletion + data erasure.
5. Deploy Redis-backed distributed rate limiting; enable in staging/production.

**Developer/ops action required.** Partial trial possible on isolated SQLite; production trial not recommended.

---

## Blocker B-5: No live AI provider configured (AI — MEDIUM for trial)

**Evidence:** No provider key in tracked repo. `get_runtime().configured == False` in a clean checkout → AI tutor returns honest HTTP 503. Real execution verified only via owner's untracked local credentials (not part of deliverable).

**Why it blocks:** Grounded AI tutor is a core part of the value proposition; without a provider, AI assistance is unavailable (honestly disclosed).

**Remediation required:**
1. Operator configures at least one free provider key (Gemini/Groq/OpenRouter free) in `backend/.env`.
2. Verify `configured == True` and tutor answers return with citations.
3. Confirm zero-cost enforcement (no paid models).

**Operator action required.** Trial can proceed with honest "AI unavailable" disclosure if B-1/B-3 are resolved, but AI features will be limited.

---

## Summary

| Blocker | Domain | Severity | Owner vs. Developer |
|---------|--------|----------|---------------------|
| B-1 | Security | Critical | Owner |
| B-2 | Security | Critical | Owner (auth required) |
| B-3 | Accessibility | Critical | Developer |
| B-4 | Operations | High | Developer/Ops |
| B-5 | AI | Medium | Operator |

**Go decision is BLOCKED** on B-1, B-2 (owner authorization), and B-3 until remediated.
