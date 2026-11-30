# Hosting Readiness & Configuration

Status: **Step 10.7 — Production static serving, SPA routing, startup entrypoint (`backend/start.py`), `Dockerfile`, and `.dockerignore` implemented (`deployment/render` branch).** Remote Docker image build and Render deployment remain **pending** (Docker is unavailable locally). Do not deploy without verifying the remote Docker build.

## 1. Local Configuration vs. Hosted Configuration

| Dimension | Local Development (`APP_ENV=development`) | Hosted Profile (`APP_ENV=hosted` / `production`) |
|---|---|---|
| Bind address (`HOST`) | `127.0.0.1` (loopback only; `0.0.0.0` rejected) | `0.0.0.0` default (loopback also permitted; arbitrary IPs rejected) |
| Port (`PORT`) | `8000` default | Dynamically assigned `PORT` from Render (`1..65535`; invalid values rejected) |
| Debug mode (`DEBUG`) | `false` default | Enforced `false` (`DEBUG=true` rejected at startup) |
| Model mode (`MODEL_MODE`) | `mock` only (`live`/unknown fail closed) | `mock` only (`live`/unknown fail closed) |
| External API (`MODEL_API_URL`, `MODEL_API_KEY`) | Optional/unused in mock mode (must be `https://` if set) | Prohibited (`ValidationError` at startup if set) |
| CORS (`CORS_ORIGINS`) | `http://localhost:5173,http://127.0.0.1:5173` (loopback only) | `[]` by default (same-origin); if set, explicit `https://` origins only (never `*` or `http://`) |
| Upload & demo policy | Arbitrary uploads allowed (`uploads_allowed=true`) via `/api/predict/*` | Arbitrary uploads blocked before multipart parsing (`403 UPLOADS_DISABLED`); bodyless `/api/demo/*` with synthetic frontend samples |
| Rate limiting | Not enforced locally | Bounded in-memory rate limiter on hosted `/api/demo/*` (`30` req / `60s` per direct peer IP, `1024`-key LRU cap) |
| API routing (frontend) | Relative `/api` via Vite dev proxy -> `http://127.0.0.1:8000` | Relative `/api` against same-origin backend (no hardcoded localhost URLs) |

## 2. Environment Variables Reference

### Required in Hosted Environment
- `APP_ENV=hosted` (or `production`): Activates the hosted configuration profile and strict cloud safeguards.
- `MODEL_MODE=mock`: Enforces mock-only demonstration inference.
- `PORT`: Dynamically injected by Render (`1`–`65535`).

### Optional in Hosted Environment
- `HOST=0.0.0.0`: Defaults to `0.0.0.0` automatically when `APP_ENV=hosted` or `production`.
- `DEBUG=false`: Defaults to `false`; setting `true` is rejected at startup.
- `CORS_ORIGINS`: Omit for same-origin deployment (`[]`, no cross-origin headers emitted). If cross-origin access is needed, provide a comma-separated list of exact `https://` origins (no paths, no wildcards).
- `MAX_IMAGE_SIZE_MB` (default `5`), `MAX_VIDEO_SIZE_MB` (default `25`), `MAX_VIDEO_DURATION_SECONDS` (default `30`), `LOG_LEVEL` (default `INFO`).

### Security Restrictions
- Never set `MODEL_API_URL` or `MODEL_API_KEY` in the hosted mock-only environment; startup fails closed if either is present.
- Never expose secrets in `VITE_*` frontend variables.
- Never use wildcard CORS (`*` or `https://*.onrender.com`).

## 3. Frontend Compatibility & Pending Changes for Subsequent Milestones

Assessment of `frontend/vite.config.js`, `frontend/package.json`, and `frontend/src/services/apiClient.js`:
- `apiClient.js` uses relative `/api/*` paths for all network requests (`/api/health`, `/api/models/status`, `/api/metrics`, `/api/predict/facial`, `/api/predict/behavioral`).
- No `VITE_*` API URLs or hardcoded `http://127.0.0.1:8000` fetch targets exist in production frontend code (only a local troubleshooting message string in `apiClient.js` and an informational label in `AboutPage.jsx`).
- `frontend/vite.config.js` keeps its local development proxy (`/api` -> `http://127.0.0.1:8000`).

**Implemented in Step 10.7 (pending remote Docker build & Render deployment verification):**
1. **Production static-file serving & SPA fallback**: In `APP_ENV=hosted`/`production`, `backend/main.py` validates `FRONTEND_DIST_DIR` (`frontend/dist` by default) at startup and serves `index.html` (`Cache-Control: no-cache`), hashed `/assets/*` (`Cache-Control: public, max-age=31536000, immutable`), and SPA navigation routes (`/`, `/facial`, `/behavioral`, `/research`, `/about`, and React Router 404 fallback) with `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Content-Security-Policy`. Missing assets, `/api/*`, dotfiles, and traversal paths return `404` JSON; invalid methods return `405` JSON.
2. **Multi-stage `Dockerfile` & `.dockerignore`**: Stage 1 (`node:24.22.3-slim`) builds `frontend/dist` via `npm ci && npm run build`; Stage 2 (`python:3.13-slim`) installs `backend/requirements.txt` (plus `libglib2.0-0` and `libgomp1`), copies only required backend runtime files and `frontend/dist`, runs as non-root `appuser` with `/tmp` at `1777`, and starts `python -m backend.start` (single Uvicorn worker bound to validated `Settings.host` and `Settings.port`).
3. **Rate-limiting & reverse-proxy trust**: `BoundedDemoRateLimitMiddleware` keys on direct socket peer IP (`scope["client"][0]`) and never trusts client-supplied `X-Forwarded-For` headers. Behind Render's reverse proxy, verify trusted proxy header handling and Render ingress rate limits during deployment; shared proxy IPs without trusted proxy configuration could cause shared rate-limit buckets.
4. **Cold-start latency review**: Review frontend `DEFAULT_TIMEOUT_MS` (`10s`) and `UPLOAD_TIMEOUT_MS` (`30s`) against Render free-tier cold starts.
