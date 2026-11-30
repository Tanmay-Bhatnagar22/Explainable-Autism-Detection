# Security and privacy policy — local research MVP

## Scope and threat model
Untrusted uploads, malformed media, oversized requests, decoder resource exhaustion, path traversal, secret exposure, unauthorized access to local proxy, misleading medical outputs and leakage of children's sensitive media. This is a local demo, not a clinical system. Public deployment and real child data processing are not approved.

## Implemented controls
| Control | Implementation / verification |
|---|---|
| Local access | Backend (`127.0.0.1:8000`) and Vite frontend (`127.0.0.1:5173`) bind to loopback only; no tunnels or public deployment. Vite dev proxy forwards `/api`; CORS allows exact configured loopback origins (`http://localhost:5173`, `http://127.0.0.1:5173`) only, never wildcard `*`. |
| Request-body & size limits | `BoundedUploadSizeMiddleware` enforces ASGI total request caps before multipart buffering (`5 MiB + 64 KiB` for facial, `25 MiB + 64 KiB` for behavioral) and rejects invalid/oversized `Content-Length` as well as absent/forged headers via chunk counting. Per-file chunked reads (`64 KiB`) enforce `5 MiB` JPEG/PNG and `25 MiB` MP4 caps. |
| Media validation | Backend-authoritative validation: allowlisted extensions (`.jpg`, `.jpeg`, `.png`; `.mp4`), declared MIME checks, magic-byte / ISO BMFF `ftyp` major-brand container checks, Pillow `verify()` + `load()` (`<= 16,000,000` pixels, `DecompressionBombWarning` treated as error), and OpenCV `VideoCapture` finite metadata (`<= 30 s`, `<= 4096x4096` and `<= 16,000,000` pixels) + bounded `5`-frame probe inside `run_in_threadpool`. Client-side validation is usability-only. |
| Temporary resource cleanup | Client filenames are never used as filesystem paths (only extension extracted via `PurePosixPath`). Video uploads stream into `tempfile.mkstemp` server-generated paths; file handles and `cv2.VideoCapture` are closed and temp files are unlinked in `finally` blocks across success, validation failure, cancellation, and internal errors. |
| Sanitized errors & logging | Standardized `{"error":{"code":...,"message":...}}` envelope; minimal logs (route/status/code only); no media bytes, filenames, temp paths, credentials, or stack traces in API responses (`debug=False`). |
| Mock-mode isolation | `MODEL_MODE=mock` default; `live` and unknown modes fail closed in `backend/config.py`. Zero outbound model API requests; frontend `apiClient.js` rejects `mode !== "mock"` or `is_simulated !== true`. |
| Hosted upload isolation & rate limiting | In `APP_ENV=hosted`/`production`, `HostedUploadPolicyMiddleware` rejects `POST`/`PUT`/`PATCH` to `/api/predict/*` (including trailing slashes) with `403 UPLOADS_DISABLED` before multipart parsing, temp-file creation, or Pillow/OpenCV execution. Safe bodyless `/api/demo/*` routes are protected by a `1024`-byte body cap and `BoundedDemoRateLimitMiddleware` (`OrderedDict` LRU capped at `1024` keys, keyed on direct socket peer IP without trusting `X-Forwarded-For`). |
| Credentials | `MODEL_API_KEY` uses Pydantic `SecretStr` with `hide_input_in_errors=True` and sanitized `get_settings()` startup errors; `.env` is gitignored and `VITE_` secrets are prohibited. |
| Hosted static serving & container hardening | In `APP_ENV=hosted`/`production`, FastAPI serves only validated `FRONTEND_DIST_DIR` (`frontend/dist`) files with `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Content-Security-Policy`, and `no-cache` for `index.html`. Traversal, dotfiles, `/api/*`, and missing assets return `404` JSON (never `index.html`). Multi-stage `Dockerfile` runs as non-root `appuser` and excludes `.env`, notebooks, tests, and weights via `.dockerignore`. |
| Dependency scanning | Backend `pip check` clean; `npm audit` reported 0 vulnerabilities; `pip-audit` reported no known vulnerabilities found (owner-reported). |
| Media privacy & UI integrity | Persistent Demo Mode banner, per-result simulated-output notice, Grad-CAM unavailable state, illustrative-only 16-frame attention, and no `localStorage`/`sessionStorage`/`IndexedDB` or server-side upload persistence. |

## Documented limitations
- **Video decoder isolation**: Leading `ftyp` box inspection, OpenCV metadata checks, and 5-frame probing do not establish full video integrity; stronger sandboxed decoder isolation and full-stream validation are required before any public or production deployment.
- **Rate limiting**: Local rate limiting (`429`) is not implemented for the loopback-only MVP.
- **Public deployment**: Public hosting would require authentication, authorization, abuse/rate controls, HTTPS reverse-proxy limits, and a separate security review (see [docs/HOSTING.md](docs/HOSTING.md)).

## Data handling
Use synthetic or authorized non-identifying samples only; never upload real children's media. Browser object URLs are revoked on replacement, removal, and unmount. Temporary validation files may exist briefly on disk during MP4 validation; cleanup cannot guarantee forensic erasure from OS caches or crash artifacts. Never commit the original notebook until its saved outputs, embedded images, file names, paths, metadata, and possible credentials have been reviewed and sanitized.

## Git hygiene
Ignore `.env`, `.env.*` (except `.env.example`), `.venv/`, `node_modules/`, `dist/`, `__pycache__/`, `.pytest_cache/`, `*.pt`, `*.pth`, `uploads/`, `datasets/`, `notebooks/*.ipynb`, and `*.log`. Review `git status` and staged diffs before committing.
