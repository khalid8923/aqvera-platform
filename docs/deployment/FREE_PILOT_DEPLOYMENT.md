# AQVERA — Free Pilot Deployment Guide

**Status:** Ready for owner deployment
**Target:** Free-tier hosting (Vercel + Render + Supabase)
**Last Updated:** 2026-12-11

---

## Prerequisites

Before starting, ensure you have accounts on:
- **GitHub** (repository: `khalid8923/aqvera-platform`)
- **Vercel** (for frontend)
- **Render** (for backend API)
- **Supabase** (for PostgreSQL database)

No paid plans required. All services have generous free tiers.

---

## 1. Supabase PostgreSQL Setup

1. Create a new Supabase project at https://supabase.com
2. Note the project reference ID (e.g., `abcdefghijklmnop`)
3. Go to **Settings → Database** and copy the connection string:
   ```
   postgresql://postgres:[YOUR-PASSWORD]@db.xxx.supabase.co:5432/postgres
   ```
4. Save the connection string securely — you'll need it for Render.
5. **Do not** enable Row Level Security yet; the app manages authorization at the application layer.

---

## 2. Render Backend Deployment

### 2.1 Create Render Web Service

1. Go to https://dashboard.render.com and click **New + → Web Service**
2. Connect your GitHub repository: `khalid8923/aqvera-platform`
3. Configure:
   - **Name:** `aqvera-api`
   - **Region:** Oregon (US West)
   - **Branch:** `release/15-user-launch`
   - **Runtime:** Python 3.11+
   - **Build Command:**
     ```bash
     pip install -r requirements.txt && alembic upgrade head
     ```
   - **Start Command:**
     ```bash
     gunicorn app.main:app --workers 2 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT --timeout 120
     ```
   - **Plan:** Free

### 2.2 Environment Variables

In Render dashboard → Environment, add:

| Key | Value | Notes |
|-----|-------|-------|
| `APP_ENV` | `production` | Required |
| `DATABASE_URL` | *from Supabase* | **Secret** - paste Supabase connection string |
| `SECRET_KEY` | *auto-generated* | Render generates this automatically |
| `CORS_ORIGINS` | `https://your-app.vercel.app` | Update after Vercel deploy |
| `AQVERA_GEMINI_API_KEY` | *your key* | Optional - for AI Tutor |
| `AQVERA_GROQ_API_KEY` | *your key* | Optional fallback |
| `AQVERA_OPENROUTER_API_KEY` | *your key* | Optional fallback |
| `AQVERA_CLOUDFLARE_API_TOKEN` | *your token* | Optional - embeddings/STT |
| `AQVERA_CLOUDFLARE_ACCOUNT_ID` | *your account ID* | Required if using Cloudflare |
| `AQVERA_AI_FALLBACK_ENABLED` | `false` | Keep false |
| `AQVERA_AI_MAX_FALLBACKS` | `0` | Zero-cost enforcement |
| `AQVERA_AI_ROUTING_MODE` | `quality` | Default routing |
| `AQVERA_PAID_PROVIDERS_ENABLED` | `false` | Zero-cost enforcement |

**Important:** Never commit real API keys to Git. Use Render's environment variable UI (values are encrypted).

### 2.3 Deploy Backend

1. Click **Create Web Service**
2. Wait for build (2-5 minutes) and deploy
3. Note the service URL: `https://aqvera-api.onrender.com`
4. Test health endpoint: `https://aqvera-api.onrender.com/health`

---

## 3. Vercel Frontend Deployment

### 3.1 Create Vercel Project

1. Go to https://vercel.com/new
2. Import `khalid8923/aqvera-platform`
3. Configure:
   - **Framework Preset:** Next.js
   - **Root Directory:** `frontend`
   - **Build Command:** `npm run build`
   - **Output Directory:** `.next`
   - **Install Command:** `npm ci`

### 3.2 Environment Variables

In Vercel dashboard → Settings → Environment Variables:

| Key | Value | Environment |
|-----|-------|-------------|
| `NEXT_PUBLIC_API_BASE_URL` | `https://aqvera-api.onrender.com` | Production |
| `NEXT_PUBLIC_APP_URL` | `https://aqvera.vercel.app` | Production |

### 3.3 Deploy Frontend

1. Click **Deploy**
2. Wait for build (2-3 minutes)
3. Note the deployment URL: `https://aqvera.vercel.app`
4. Test the deployment: visit the URL and verify login/register works

---

## 4. Connect Frontend to Backend

1. In Render dashboard → your backend service → **Settings** → **Environment**
2. Update `CORS_ORIGINS` to your Vercel URL:
   ```
   CORS_ORIGINS=https://aqvera.vercel.app
   ```
3. Save and wait for auto-redeploy (1-2 minutes)

---

## 5. Database Migration

The backend automatically runs `alembic upgrade head` on startup. For the first deploy:

1. In Render dashboard → your backend service → **Shell** tab
2. Run:
   ```bash
   alembic upgrade head
   ```
2. Verify migration:
   ```bash
   alembic current
   ```

---

## 6. Seed Demo Data (Optional)

For the competition demo, seed the Math 101 vertical slice:

1. In Render shell:
   ```bash
   DATABASE_URL="postgresql://..." python scripts/seed_math_101.py
   ```
   (Use the Supabase connection string)

2. Verify:
   ```bash
   curl https://aqvera-api.onrender.com/courses/public | jq '.[] | select(.course_code=="MATH101")'
   ```

---

## 6. AI Provider Configuration (Optional)

The AI Tutor works with zero-cost providers. At least one required:

| Provider | Free Tier | Setup |
|----------|-----------|-------|
| **Google Gemini** | 1.5 Flash free tier | Get key at https://aistudio.google.com |
| **Groq** | Free tier | Get key at https://console.groq.com |
| **OpenRouter** | Free models | Get key at https://openrouter.ai |
| **Cloudflare** | 10k neurons/day | Dashboard → Workers AI |

Add at least one API key in Render environment variables. The system auto-detects available providers.

**Zero-cost enforcement is automatic:** The runtime enforces a $0.00 daily/monthly budget. Paid models are blocked unless `AQVERA_PAID_PROVIDERS_ENABLED=true`.

---

## 7. Verification Checklist

After deployment, verify:

- [ ] Backend health: `GET https://aqvera-api.onrender.com/health` → `{"status":"ok"}`
- [ ] Frontend loads: `https://aqvera.vercel.app` shows landing page
- [ ] Register new user → redirects to onboarding
- [ ] Complete onboarding → redirected to dashboard
- [ ] Browse catalog → see Math 101 course
- [ ] Enroll in Math 101 → appears in "My Learning"
- [ ] Open lesson → content renders, "Start learning" works
- [ ] AI Tutor → ask a question → get response with citations
- [ ] Complete assessment → see grade and explanations
- [ ] Progress page shows mastery updates
- [ ] Switch language (EN/AR) → RTL/LTR works
- [ ] Mobile viewport → responsive, touch-friendly
- [ ] Sign out → sign in → progress persists

---

## 8. Known Limitations (Free Tier)

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| Render free tier spins down after 15min inactivity | First request after idle takes ~30s | Acceptable for demo |
| Supabase free tier: 500MB DB, 1GB bandwidth | Sufficient for pilot | Monitor usage |
| Vercel free tier: 100GB bandwidth | Sufficient for demo | Monitor usage |
| AI rate limits: Gemini 10 RPM, Groq 30 RPM | Concurrent users limited | Queue or queue warnings |
| No automated backups on free tiers | Manual backup needed | Document restore procedure |
| No custom domain on free tiers | Subdomain only | Acceptable for demo |

---

## 9. Rollback Procedure

If deployment fails:
1. Render: Click **Rollback** in deploy history
2. Vercel: Click **Promote to Production** on previous deployment
3. Database: Alembic downgrade not supported; restore from Supabase backup if needed

---

## 10. Owner Actions Required

Before the trial, the repository owner **must**:

1. [ ] Rotate all API keys in `backend/.env` (they may be compromised in history)
2. [ ] Authorize Git history rewrite to remove sensitive data (or accept residual risk)
3. [ ] Create Supabase project and provide connection string
4. [ ] Create Render/Vercel accounts and link repository
5. [ ] Add at least one AI provider API key in Render environment
6. [ ] Update `CORS_ORIGINS` in Render after Vercel deployment
7. [ ] Run `alembic upgrade head` on production database
8. [ ] Verify all checklist items in Section 7

---

## 11. Support & Troubleshooting

| Issue | Likely Cause | Fix |
|-------|--------------|-----|
| Backend 500 on startup | DB connection string wrong | Check `DATABASE_URL` format |
| Frontend 404 on API calls | CORS misconfigured | Check `CORS_ORIGINS` in Render |
| AI Tutor returns 503 | No provider configured | Add API key in Render env |
| Migrations fail | DB schema mismatch | Check alembic versions |
| Frontend build fails | Node version mismatch | Use Node 20+ |

---

## 12. Security Reminders

- **Never** commit `.env` files with real values
- **Never** commit database backups or uploads
- **Rotate** all API keys after the trial
- **Enable** 2FA on all provider accounts
- **Monitor** Render/Vercel/Supabase dashboards for usage

---

**End of Deployment Guide**

For questions or issues, refer to the mission documentation in `docs/readiness/`.