# Explainable Multimodal Deep Learning Framework for Early Autism Detection

**Status: Local mock-first research demonstration MVP (Phases 1–8 implemented and verified).** Real hosted model inference is deferred (`MODEL_MODE=mock` only). This application is an academic research prototype and is **not** a clinical diagnostic or screening tool.

## Overview & Research Objectives
This prototype demonstrates the end-to-end local workflow of an explainable deep learning research project based on `Explainable_Multimodal_Deep_Learning_Framework_for_Early_Autism_Detection(1).ipynb`:
- **Facial Emotion Branch**: EfficientNet-B0 (`1280 -> 512` embedding, RGB `224x224`) across six emotion labels: `Natural`, `anger`, `fear`, `joy`, `sadness`, `surprise`. Facial emotion categories are model outputs only and **do not** establish autism status.
- **Behavioural Branch**: MobileNetV3-Small (`576` features) + 2-layer bidirectional LSTM (`128` hidden) + temporal softmax attention over `16` sampled frames (`0=TD`, `1=ASD`).
- **Independent Branches**: No validated multimodal fusion model or combined autism risk score is implemented.

## Key Features
- **Hosted Demonstration Mode (Steps 10.6–10.7)**: When `APP_ENV=hosted` or `production`, FastAPI serves the compiled `frontend/dist` SPA directly with security headers, blocks arbitrary media uploads to `/api/predict/*` before multipart parsing (`403 UPLOADS_DISABLED`), and serves built-in synthetic demonstration workflows via bodyless `/api/demo/*` endpoints. A root `Dockerfile` and `.dockerignore` prepare single-container deployment (remote Render Docker build pending).
- **Authoritative Bounded Upload Validation**: ASGI request-body caps (`64 KiB` multipart overhead), chunked reading, magic-byte/container inspection, Pillow decoding (JPEG/PNG), and OpenCV metadata/5-frame probing (MP4) with automatic temporary-file cleanup.
- **Interactive React + Vite Frontend**: Responsive light-theme UI with persistent Demo Mode banner, research disclaimers, drag-and-drop local image/video previews (object URLs revoked on change/unmount), six-class emotion bars, 16-frame illustrative temporal attention Recharts bar chart, and saved notebook metrics with ablation comparison.
- **Explainability Boundaries**: Grad-CAM is explicitly marked unavailable in Demo Mode (no fabricated heatmaps); temporal attention weights are explicitly marked illustrative and unrelated to events in uploaded videos.

## System Architecture & Technology Stack
- **Frontend**: React `19.3.1`, Vite `6.4.6`, Tailwind CSS `4.3.5` (`@tailwindcss/vite`), React Router `7.18.7`, Lucide React `0.475.0`, Recharts `2.15.4`, Node.js `24.22.3`, npm `11.19.1`.
- **Backend**: Python `3.13.3`, FastAPI `0.165.0`, Pydantic `2.14.4`, `pydantic-settings 2.16.3`, Uvicorn `0.54.0`, Pillow `13.0.0`, `opencv-python-headless 5.1.0.95`, `python-multipart 0.0.34`.
- **Testing**: `pytest 9.2.0`, `httpx 0.29.0`, and Node built-in `node --test`.
- **Runtime Boundary**: Browser → Vite dev proxy (`127.0.0.1:5173/api`) → FastAPI (`127.0.0.1:8000`) → `upload_validation` → `mock_service` → Pydantic response schemas. No database, authentication, or outbound model API calls.

## Repository Structure
```text
Explainable-Autism-Detection/
  backend/
    main.py
    config.py
    routes/{metrics.py,predict.py}
    schemas/{analysis.py,common.py,metrics.py}
    services/{mock_service.py,upload_validation.py}
    mocks/{behavioral_response.json,facial_response.json,research_metrics.json}
    .env.example
    requirements.txt
  frontend/
    index.html
    package.json
    package-lock.json
    vite.config.js
    src/
      App.jsx
      index.css
      main.jsx
      components/{common,results,ui,upload}/
      hooks/{useAnalysisRequest.js,useBackendStatus.js,useMediaUpload.js,useResearchMetrics.js}
      layouts/AppLayout.jsx
      lib/{mediaValidation.js,utils.js}
      pages/{AboutPage.jsx,BehavioralPage.jsx,FacialPage.jsx,HomePage.jsx,NotFoundPage.jsx,ResearchPage.jsx}
      services/apiClient.js
    tests/frontend.test.mjs
  tests/
    test_config.py
    test_main.py
    test_mock_service.py
    test_routes_and_validation.py
    test_schemas.py
  docs/{API_SPEC.md,ARCHITECTURE.md,HOSTING.md,PRD.md}
  AGENTS.md
  SECURITY.md
  TASKS.md
```

## Installation & Environment Configuration
Prerequisites: **Python 3.13+**, **Node.js 24+** (`24.22.3` tested), **npm 11+** (`11.19.1` tested), **Git**.

### 1. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```
Key defaults in `backend/.env.example` (size values are interpreted as **MiB**):
- `HOST=127.0.0.1`, `PORT=8000`
- `MODEL_MODE=mock` (live mode fails closed)
- `MODEL_API_URL=` / `MODEL_API_KEY=` (leave empty)
- `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`
- `MAX_IMAGE_SIZE_MB=5`, `MAX_VIDEO_SIZE_MB=25`, `MAX_VIDEO_DURATION_SECONDS=30`

### 2. Frontend Setup
```powershell
cd frontend
npm ci
```

## Local Startup Commands
Terminal 1 (Backend on loopback `127.0.0.1:8000`):
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```
Terminal 2 (Frontend on loopback `127.0.0.1:5173`):
```powershell
cd frontend
npm run dev -- --host 127.0.0.1
```
Open `http://127.0.0.1:5173` in a local browser. FastAPI Swagger UI is available at `http://127.0.0.1:8000/docs`.

## Application Routes & API Endpoints
- **Frontend Routes**: `/` (Home), `/facial` (Facial Analysis), `/behavioral` (Behavioural Analysis), `/research` (Research & Performance), `/about` (About), `*` (Not Found).
- **Backend Endpoints**:
  - `GET /api/health` — process health (`{"status":"ok"}`).
  - `GET /api/models/status` — mode, fixture-backed demo route availability, and explainability flags.
  - `POST /api/predict/facial` — validates multipart `file` (JPEG/PNG) and returns fixed facial example.
  - `POST /api/predict/behavioral` — validates multipart `file` (MP4) and returns fixed behavioural example with 16-frame illustrative attention.
  - `GET /api/metrics` — saved notebook evaluation metrics.

## Media Upload Restrictions
- **Images**: `.jpg`, `.jpeg`, `.png` (`image/jpeg`, `image/png`); max **5 MiB**; max **16 million pixels**.
- **Videos**: `.mp4` (`video/mp4`, ISO BMFF `ftyp` container check); max **25 MiB**; max **30 seconds**; max **4096 × 4096** (and **16 million pixels**); bounded **5-frame** OpenCV probe.
- **Multipart Overhead**: **64 KiB** allowance enforced at the ASGI layer before multipart buffering.

## Notebook-Reported Research Metrics
| Notebook Experiment | Test Size | Accuracy | Additional Metric |
|---|---:|---:|---|
| Facial emotion (EfficientNet-B0) | 900 | 41.33% | Macro F1 `0.2689` |
| Behavioral with temporal attention | 200 | 64.00% | ROC-AUC `0.7435` · ASD recall `45.19%` |
| Behavioral without attention (ablation) | 200 | 54.00% | ROC-AUC `0.6613` |

Source: original notebook cells 366, 384, 394, 398, 401–402. Saved outputs only; **not** independently reproduced or clinically validated.

## Testing & Verification Summary
### Automated Verification
```powershell
# Backend tests & dependency check (from repository root)
.\backend\.venv\Scripts\python.exe -m pytest -v
.\backend\.venv\Scripts\python.exe -m pip check

# Frontend unit tests, production build & audit (from frontend/)
npm test
npm run build
npm audit
```
- **Backend `pytest`**: **67 passed**, 0 failed, 0 skipped (1 non-blocking `StarletteDeprecationWarning` on `httpx`/`httpx2` in `fastapi.testclient`).
- **Frontend `node --test`**: **5 passed**, 0 failed, 0 skipped (API contract & client media validation).
- **Frontend production build**: `npm run build` succeeded (`vite v6.4.6`).
- **Dependency checks**: `pip check` reported no broken requirements; `npm audit` reported `0` vulnerabilities; `pip-audit` reported no known vulnerabilities found (as reported by the project owner).

### Manual Browser Verification (Owner-Performed)
Verified manually in a local browser across `/`, `/facial`, `/behavioral`, `/research`, `/about`, and 404 routes: synthetic facial JPEG/PNG upload and simulated `joy` (72.0%) / 6-class bars / Grad-CAM unavailable state; unsupported file rejection; synthetic behavioural MP4 upload, metadata, simulated `TD` (60.0%) / `ASD` (40.0%), and 16-frame illustrative attention Recharts chart; `GET /api/metrics` and ablation comparison chart; backend offline recovery; Clear/Reset, file replacement, in-flight cancellation, navigation during active requests, duplicate-submission prevention, mobile/tablet responsiveness, basic keyboard navigation, and browser console review.

*Note*: These checks establish functional MVP behaviour for the verified flows and do not constitute exhaustive concurrency/race-condition testing, full WCAG accessibility certification, or clinical validation.

## Known Limitations & Usability Notes
- **Mock-only inference**: Live model API integration is deferred; `MODEL_MODE=live` fails closed.
- **Video integrity scope**: Leading `ftyp` header inspection, OpenCV metadata checks, and 5-frame probing do not establish full video integrity; stronger decoder isolation is required before public/production use.
- **Duplicate invalid-file error messages**: Client-side file validation errors currently appear in both the upload widget alert and the results state panel.
- **Generic proxy 500 on backend offline**: When the backend is stopped while Vite is running, the Vite dev proxy returns a generic HTTP 500 rather than a structured `BACKEND_UNAVAILABLE` JSON envelope.
- **Production JS bundle size**: Recharts contributes to a ~765.69 kB minified JS bundle (non-blocking for local research use).

## Security, Privacy & Disclaimers
See [SECURITY.md](file:///c:/Users/HP/.vscode/Explainable-Autism-Detection/SECURITY.md) for enforced controls and [docs/HOSTING.md](file:///c:/Users/HP/.vscode/Explainable-Autism-Detection/docs/HOSTING.md) for future cloud hosting requirements. Never upload real children's photographs or videos. This software is **not** a medical device or diagnostic tool.
