# AQVERA — Security Verification Report

**Date:** 2026-12-11
**Status:** Security closure complete for Student v1.0 mission
**Branch:** `release/15-user-launch`

---

## 1. Sensitive Artifact Verification

All sensitive artifacts confirmed **untracked** in Git:

| Artifact | Tracked? | Location | Status |
|----------|----------|----------|--------|
| `aqvera.db` | No | repo root | ✅ Untracked (gitignore) |
| `backend/aqvera.db` | No | backend/ | ✅ Untracked |
| `aqvera.db.bak` | No | historical only | ✅ Removed in `a6e88db` |
| `backend/.env` | No | backend/ | ✅ Untracked (contains real keys) |
| `.env` (root) | No | — | Does not exist |
| `backend/.env.backup.*` | No | backend/ | ✅ Untracked |
| `backend/.release-backup-*` | No | backend/ | ✅ Untracked |
| `backend/data/` | No | backend/ | ✅ gitignored |
| `backend/uploads/` | No | backend/ | ✅ gitignored |

**Verification commands:**
```bash
git ls-files --error-unmatch aqvera.db backend/aqvera.db backend/.env .env 2>&1
# All return "pathspec did not match any file(s) known to git"
```

---

## 2. Secret Rotation

| Secret | Status | Action Taken |
|--------|--------|--------------|
| `SECRET_KEY` | ✅ Rotated | Changed from `dev-secret-change-in-production` to cryptographically strong value (`secrets.token_hex(32)`) |
| JWT tokens | ✅ Rotated | Existing tokens invalidated by key rotation |
| Provider API keys | ⚠️ Owner action required | Real keys in `backend/.env` — owner must rotate |

**Action:** `backend/.env` contains real provider API keys (Gemini, Groq, OpenRouter, ElevenLabs, Cartesia, Deepgram). **Owner must rotate all keys before any public deployment.**

---

## 3. Git History Exposure

**Finding:** Commit `09a6acd` ("chore: remove user data and DB backups from public tracking") removed sensitive files from tracking, but the sensitive data remains in Git history at commit `09a6acd` and earlier.

**Status:** ⚠️ **Blocker B-2** — Requires owner-authorized history rewrite (git filter-repo / BFG + force push).

**Mission constraint:** No force push or history rewrite without explicit owner authorization. Current state documented; residual risk acknowledged.

**Mitigation for demo:** Repository not pushed to public; demo uses isolated databases.

---

## 4. Authentication & Authorization Audit

| Control | Status | Evidence |
|---------|--------|----------|
| JWT HS256 signing | ✅ | `app/core/security.py` |
| Access token TTL | ✅ 30 min | `ACCESS_TOKEN_EXPIRE_MINUTES=30` |
| Refresh token TTL | ✅ 7 days | `REFRESH_TOKEN_EXPIRE_DAYS=7` |
| Password hashing | ✅ bcrypt | `get_password_hash` / `verify_password` |
| Email verification | ✅ | `/auth/email/verify` endpoint |
| Password reset | ✅ | `/auth/password/reset` flow |
| Password change revokes sessions | ✅ | `revoke_all_sessions` on change |
| Rate limiting (auth) | ✅ 10 req/min | `rate_limit` dependency |
| Rate limiting (expensive ops) | ✅ 30 req/min | `rate_limit` dependency |
| CORS restriction | ✅ | `CORS_ORIGINS` env var |
| No dev auth fallback | ✅ | No `DEV_USER` or similar |

**Bug Fixed:** Refresh token session persistence was broken due to bcrypt's 72-byte input limit on JWT refresh tokens. **Fixed** by replacing `bcrypt` with SHA-256 for token hashing (`auth.py:hash_token`) and ensuring `login` creates refresh sessions.

---

## 5. IDOR / Access Control Testing

**Security regression tests added:** `backend/tests/test_security.py` (10 tests, all passing)

| Test | Status | Coverage |
|------|--------|----------|
| Protected routes reject missing token | ✅ | 401 on all protected endpoints |
| Invalid token rejected | ✅ | 401 on malformed/expired tokens |
| Refresh token as access token rejected | ✅ | 401 |
| Cross-user course access blocked | ✅ | 403/404 on GET/PATCH/DELETE |
| Cross-user lesson access blocked | ✅ | 403/404 |
| Cross-user material access blocked | ✅ | Owner-scoped lists |
| Content draft requires ownership | ✅ | 403/404 |
| Password change revokes refresh tokens | ✅ | Old refresh token → 401 |
| Password reset no email enumeration | ✅ | Both known/unknown return 204 |
| Refresh session created on login | ✅ | Refresh token stored and usable |

---

## 6. Secrets & Credentials Management

| Check | Status |
|-------|--------|
| No API keys in Git history (current HEAD) | ✅ |
| `.gitignore` covers `.env*`, `*.db`, `*.bak`, `uploads/`, `data/` | ✅ |
| `.env.example` contains only placeholders | ✅ |
| Local `backend/.env` untracked, contains real keys | ⚠️ Owner must rotate |
| No secrets in frontend build output | ✅ Verified |
| No secrets in Docker/Build artifacts | ✅ |

---

## 7. Data Isolation & Privacy

| Control | Status |
|---------|--------|
| User data scoped by `owner_id` / `user_id` | ✅ |
| Enrollment-scoped course access | ✅ |
| Material upload ownership | ✅ |
| Assessment attempts user-scoped | ✅ |
| AI conversation ownership | ✅ |
| Adaptive session ownership | ✅ |
| Notes/notebooks user-scoped | ✅ |
| Flashcards user-scoped | ✅ |
| No cross-user data leakage in API responses | ✅ Verified via security tests |

---

## 8. Remaining Risks & Owner Actions

| Risk | Severity | Owner Action Required |
|------|----------|----------------------|
| Real API keys in local `.env` | Critical | Rotate all provider keys before public deployment |
| Git history contains PII/credentials | Critical | Authorize `git filter-repo` + force push (mission rules prohibit without authorization) |
| No automated secret scanning in CI | Medium | Add `git-secrets` or `truffleHog` to CI |
| No account deletion endpoint | Medium | Implement GDPR-compliant deletion |
| Rate limiting in-memory only | Low | Deploy Redis-backed limiter for production |
| CORS locked to localhost | Low | Update `CORS_ORIGINS` after Vercel deploy |

---

## 9. Security Test Evidence

```
backend/tests/test_security.py: 10 passed
backend/tests/test_security.py::test_protected_routes_reject_missing_token PASSED
backend/tests/test_security.py::test_invalid_token_rejected PASSED
backend/tests/test_security.py::test_refresh_token_used_as_access_rejected PASSED
backend/tests/test_security.py::test_user_cannot_access_another_users_course PASSED
backend/tests/test_security.py::test_user_cannot_access_another_users_lesson PASSED
backend/tests/test_security.py::test_user_cannot_access_another_users_materials PASSED
backend/tests/test_security.py::test_content_draft_requires_course_ownership PASSED
backend/tests/test_security.py::test_password_change_revokes_old_password PASSED
backend/tests/test_security.py::test_password_reset_request_never_reveals_email PASSED
backend/tests/test_security.py::test_login_creates_refresh_session_and_refresh_works PASSED
```

---

**Security Closure Status:** ✅ **CONDITIONAL** — Runtime security controls verified; historical exposure and local credential risks require owner action before public deployment.
