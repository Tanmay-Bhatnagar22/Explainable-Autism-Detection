# Hosting Readiness Assessment

Status: **Assessment only — not implemented.** The current application is configured strictly for local loopback demonstration (`127.0.0.1:5173` and `127.0.0.1:8000`). Do not deploy publicly without completing the controls below.

## 1. Local Configuration vs. Proposed Hosting Configuration

| Dimension | Current Local MVP | Proposed Future Hosting |
|---|---|---|
| Bind addresses | `127.0.0.1:8000` (backend), `127.0.0.1:5173` (Vite dev) | Reverse proxy (Nginx/Caddy/cloud ingress) TLS termination -> Uvicorn `0.0.0.0:$PORT` inside container |
| API routing | Vite dev proxy forwards `/api` to `http://127.0.0.1:8000` | Reverse proxy routes `/api/*` to FastAPI and serves static `frontend/dist/` (or `VITE_API_BASE_URL` if split origins) |
| CORS | `http://localhost:5173,http://127.0.0.1:5173` (loopback-only validator in `config.py`) | Explicit HTTPS production frontend origin(s) in `CORS_ORIGINS` (requires updating `LOOPBACK_HOSTS` check in `backend/config.py`) |
| Model mode | `MODEL_MODE=mock` only | Remains `mock` for public demo unless live gate in `SECURITY.md` is approved |

## 2. Required Changes Before Hosting
1. **Production API routing**: Vite's `server.proxy` in `frontend/vite.config.js` is development-only. Serve `frontend/dist/` behind a reverse proxy that routes `/api/*` to FastAPI, or configure explicit origin routing.
2. **Environment variables & CORS**:
   - Update `backend/config.py` host/CORS validators to allow configured production HTTPS origins (never `*`) while keeping `MODEL_MODE=mock` fail-closed.
   - Never expose `MODEL_API_KEY` or backend secrets in `VITE_*` variables.
3. **Production frontend serving**: Build static assets (`npm run build` -> `frontend/dist/`) and serve via CDN or reverse proxy with `Cache-Control` and SPA fallback (`index.html`) for client-side routes (`/facial`, `/behavioral`, `/research`, `/about`).
4. **Backend startup command**: Run Uvicorn with bounded workers and proxy headers, e.g. `uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1` (single/bounded workers to cap memory under concurrent media validation).
5. **Linux dependency compatibility**: `opencv-python-headless` on minimal Linux containers (`python:3.13-slim`) may require system shared libraries (e.g., `libglib2.0-0`, `libgl1` or `libgomp1`); verify container image builds cleanly with `pip check`.
6. **Memory, request processing & timeouts**:
   - Configure reverse-proxy `client_max_body_size` (e.g. `26m`) to match `BoundedUploadSizeMiddleware` (`25 MiB + 64 KiB`).
   - Account for concurrent Pillow/OpenCV threadpool memory usage; enforce ingress rate limiting (`429`) and reverse-proxy timeouts (`>= 30s`).
   - Cold starts on serverless/container platforms may delay initial `/api/health` and `/api/metrics` requests; frontend `DEFAULT_TIMEOUT_MS` (`10s`) and `UPLOAD_TIMEOUT_MS` (`30s`) should be reviewed against platform cold-start latency.
7. **Upload privacy & decoder isolation**:
   - Before accepting untrusted public uploads, isolate video/image decoding in an unprivileged sandboxed worker/container, enforce full-stream validation beyond the 5-frame probe, and complete an independent security/privacy review.
