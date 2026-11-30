# Explainable Multimodal Deep Learning Framework for Early Autism Detection

![Version](https://img.shields.io/badge/version-0.1.0-0F766E)
![Deployment](https://img.shields.io/badge/deployment-Render%20(Live)-2563EB)
![Python](https://img.shields.io/badge/Python-3.13-3776AB)
![React](https://img.shields.io/badge/React-19-61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688)
![Docker](https://img.shields.io/badge/Docker-Multi--Stage-2496ED)
![Inference](https://img.shields.io/badge/inference-Mock%20Only-D97706)
![License](https://img.shields.io/badge/license-Apache--2.0-blue)

An academic research web application demonstrating an explainable multimodal deep learning workflow for early autism detection research—covering two independent analysis branches (**facial emotion classification** and **behavioural movement analysis**) with explicit explainability boundaries and privacy-first engineering.

The **v0.1.0 MVP** is deployed and verified on Render in **synthetic/mock-only mode** (`MODEL_MODE=mock`). It serves as an interactive research and engineering demonstration and is **not** a clinical diagnostic or screening tool.

---

## Live Demonstration

**Hosted URL:** https://explainable-autism-detection.onrender.com

- **Zero setup required:** Access the full React UI and FastAPI backend directly in your browser.
- **Synthetic-only workflows:** Hosted facial and behavioural demonstrations use locally bundled, non-identifying synthetic visual assets (a `224×224` geometric facial illustration and a 16-frame pose schematic) paired with bodyless `/api/demo/*` endpoints.
- **Public uploads disabled:** Arbitrary image and video uploads to `/api/predict/*` are blocked before multipart parsing (`403 UPLOADS_DISABLED`) to protect privacy and prevent untrusted media decoding on the public internet.
- **Free-tier cold starts:** The service runs on Render's Free plan and spins down after inactivity; initial requests after idle periods may experience cold-start delays.

---

## Important Research and Medical Disclaimer

> **Academic Research Prototype Only — Not a Medical Device**
>
> - All inference outputs in v0.1.0 are **fixed simulated examples** (`mode: "mock"`, `is_simulated: true`), not predictions computed from user media or trained production models.
> - This application **does not diagnose, screen for, or assess autism**.
> - **Facial emotion predictions** (`Natural`, `anger`, `fear`, `joy`, `sadness`, `surprise`) are emotion model categories only and **are not autism diagnoses**.
> - **Behavioural classification scores** (`TD` / `ASD`) are fixed demonstration values, not clinical probabilities or individual risk scores.
> - **Temporal attention weights** (16 frame indices) are **illustrative** examples rather than learned model explanations.
> - **Grad-CAM** visual explanations are explicitly marked **unavailable** in mock mode rather than fabricating heatmaps.
> - **No clinically validated model or multimodal fusion** is implemented; the two branches remain strictly independent.

---

## Key Features

### Implemented Features (v0.1.0)
- **Facial Analysis Demonstration:** Independent branch displaying six-class emotion probability distributions, simulated prediction summary, and explicit Grad-CAM unavailable state.
- **Behavioural Analysis Demonstration:** Independent branch displaying `TD` / `ASD` example scores and a Recharts 16-frame illustrative temporal attention bar chart.
- **Probability & Ablation Visualizations:** Interactive Recharts distributions and saved reference-notebook evaluation metrics (`GET /api/metrics`) including temporal attention ablation comparison.
- **Research-Oriented Interface:** Persistent Demo Mode banner, per-result simulated-output notices, medical/privacy disclaimers, and dedicated Research and About pages.
- **Capability-Driven Fail-Closed Frontend:** `apiClient.js` validates `/api/models/status` capabilities before enabling UI actions; offline or malformed capability responses fail closed with retry controls.
- **Hosted Synthetic-Only Demonstrations:** In `APP_ENV=hosted`, file uploaders are hidden, synthetic assets are rendered, and bodyless `POST /api/demo/facial` and `POST /api/demo/behavioral` endpoints return deterministic mock fixtures.
- **Public Upload Restrictions:** In hosted mode, `POST`/`PUT`/`PATCH` requests to `/api/predict/*` (including trailing-slash and normalized path variants) are rejected with `403 UPLOADS_DISABLED` at the ASGI layer before multipart parsing.
- **Local Media Validation (Local Mode Only):** In `APP_ENV=development`/`test`, `/api/predict/facial` and `/api/predict/behavioral` enforce bounded ASGI body caps, extension/MIME/magic-byte checks, Pillow image decoding (`<= 5 MiB`, `<= 16 MP`), and OpenCV MP4 metadata + 5-frame probing (`<= 25 MiB`, `<= 30 s`, `<= 4096×4096`) with `finally` temp-file cleanup.
- **Responsive Frontend & Structured Error Handling:** Mobile-friendly Tailwind CSS layout, revocable browser object URLs, request cancellation, stale-response protection, and normalized `{"error":{"code","message"}}` JSON envelopes.
- **Automated Testing:** 126 backend `pytest` tests and 7 frontend `node --test` contract/validation tests.

### Planned Features (Not Implemented in v0.1.0)
- Live trained model inference (`MODEL_MODE=live` currently fails closed) and verified external model API integration.
- Real Grad-CAM heatmaps and learned temporal attention explanations.
- Independent clinical/statistical evaluation and multimodal fusion research.

---

## System Architecture

```mermaid
flowchart LR
  User["User Browser"] -->|"HTTPS / Local HTTP"| SPA["React + Vite Frontend"]

  subgraph Hosted["Hosted Runtime (Docker on Render · APP_ENV=hosted)"]
    direction TB
    SPA -->|"GET / & /assets/* & SPA routes"| Static["FastAPI Static & SPA Handler\n(CSP, Security Headers, Cache-Control)"]
    SPA -->|"GET /api/models/status\nuploads_allowed=false"| Cap["Capability & Health Routes"]
    SPA -->|"POST /api/demo/facial\nPOST /api/demo/behavioral\n(bodyless + synthetic UI assets)"| SecMW["ASGI Security Middleware\n(CORS, 403 Upload Block,\n429 Rate Limit, 1024B Cap)"]
    SecMW -->|"/api/predict/* -> 403 UPLOADS_DISABLED"| Block["Rejected Before Multipart Parsing"]
    SecMW -->|"/api/demo/*"| MockSvc["Mock Inference Service\n(Fixed JSON Fixtures)"]
    MockSvc --> Viz["Result & Explanation Visualization\n(6-Class Bars, Illustrative Attention,\nGrad-CAM Unavailable)"]
  end

  subgraph Local["Local Development Mode (APP_ENV=development)"]
    direction TB
    Vite["Vite Dev Server (127.0.0.1:5173)\n/api Proxy"] -->|"POST /api/predict/*\n(uploads_allowed=true)"| Val["Bounded Upload Validation\n(Pillow / OpenCV 5-Frame Probe)"]
    Val --> LocalMock["Mock Inference Service\n(Fixed JSON Fixtures)"]
  end
```

*Note: No trained ML models are active in either mode; both local and hosted workflows return deterministic mock fixtures.*

---

## Technology Stack

| Category | Technologies | Purpose |
|---|---|---|
| **Frontend** | React 19, Vite 6, Tailwind CSS v4, React Router 7, Recharts 2, Lucide React | Single-page UI, client-side routing, responsive styling, probability/attention/ablation charts |
| **Backend** | Python 3.13, FastAPI 0.165, Pydantic v2, pydantic-settings, Uvicorn 0.54, python-multipart | Typed REST API, configuration validation, ASGI middleware, static/SPA serving |
| **Data & Media Processing** | Pillow 13, OpenCV Headless (`opencv-python-headless`), NumPy 2 | Local-mode JPEG/PNG pixel-bound decoding and MP4 metadata/5-frame probing |
| **Testing** | pytest 9, HTTPX, FastAPI TestClient, Node.js `node --test` | Backend unit/integration/security tests and frontend contract/validation tests |
| **Cybersecurity** | ASGI policy & body-limit middlewares, bounded LRU rate limiter, CSP & security headers, Pydantic `SecretStr` | Pre-multipart hosted upload blocking, DoS/abuse mitigation, XSS/clickjacking defense, secret masking |
| **DevOps & Deployment** | Docker (3-stage digest-pinned build), `.dockerignore`, Render Blueprint (`render.yaml`) | Reproducible non-root containerization and single-service cloud hosting |

---

## Security and Privacy

### Implemented Controls
- **Mock-Only Hosted Configuration:** `MODEL_MODE=mock` enforced at startup; `live`, unknown modes, `DEBUG=true`, and `MODEL_API_URL`/`MODEL_API_KEY` fail closed in `hosted`/`production`.
- **Public Media Upload Restrictions:** `HostedUploadPolicyMiddleware` blocks `POST`/`PUT`/`PATCH` to `/api/predict/*` (including trailing-slash and normalized variants) with `403 UPLOADS_DISABLED` before multipart parsing, temp-file creation, or Pillow/OpenCV execution.
- **Local File Validation:** Local-only uploads enforce `5 MiB` (image) / `25 MiB` (video) caps, `64 KiB` multipart overhead, container/magic-byte checks, decompression-bomb protection (`<= 16 MP`), and `finally` temp-file deletion.
- **Request-Body Restrictions:** Bodyless `/api/demo/*` endpoints enforce a `1024`-byte ASGI cap (`413 PAYLOAD_TOO_LARGE`) and reject non-empty payloads (`400 INVALID_REQUEST`).
- **Rate Limiting & Proxy Caveat:** `BoundedDemoRateLimitMiddleware` applies an in-memory `OrderedDict` LRU limiter (`30` requests / `60s`, `1024`-key cap) keyed on direct socket peer IP (`scope["client"][0]`) without trusting `X-Forwarded-For`. Behind Render's reverse proxy, shared proxy IPs may share rate-limit buckets.
- **CORS Configuration:** Restrictive explicit origins only (loopback locally; same-origin `[]` default or explicit `https://` in hosted mode; wildcard `*` rejected).
- **Content Security Policy & Security Headers:** Hosted static/SPA responses include `Content-Security-Policy` (`script-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Cache-Control: no-cache` on `index.html`.
- **Container Hardening:** Multi-stage `Dockerfile` uses immutable SHA256-pinned `node:24.22.3-trixie-slim` and `python:3.13.18-slim-trixie` base images, runs `frontend-builder` as non-root `node` (`npm 11.21.3`), applies targeted Debian security upgrades (`libzstd1`, `passwd`, `login.defs` verified via `dpkg --compare-versions`), strips `pip`/`ensurepip`/`setuptools`/`wheel` from the runtime filesystem, keeps `/app` and `/opt/venv` root-owned (non-writable by `appuser`), and executes as non-root `appuser`.

### Recorded Container Vulnerability Assessment (Docker Scout)

| Environment | Critical | High | Medium | Low | Unspecified |
|---|---:|---:|---:|---:|---:|
| Production runtime | 0 | 0 | 1 | 28 | 0 |
| Frontend builder | 4 | 30 | 28 | 29 | 2 |
| Backend builder | 0 | 6 | 3 | 28 | 2 |

- These counts reflect recorded local Docker Scout scans prior to push, not permanent security guarantees; the application is **not** claimed to be vulnerability-free or production-certified.
- `frontend-builder` findings originate from `esbuild`'s embedded Go standard library (used only during `vite build` and discarded before the runtime image).
- `backend-builder` high findings are attributed to `pip`'s vendor inventory (`pip` and `ensurepip` are removed from the runtime filesystem, though underlying base OCI layers remain in image history).
- Builder-stage remediation is deferred and residual risks were accepted for this restricted mock-only MVP; the remote Render-built image has not been independently scanned, and licensing/supply-chain attestation reviews remain pending.

See [SECURITY.md](SECURITY.md) and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for full details.

---

## Repository Structure

```text
Explainable-Autism-Detection/
├── backend/
│   ├── mocks/
│   │   ├── behavioral_response.json
│   │   ├── facial_response.json
│   │   └── research_metrics.json
│   ├── routes/
│   │   ├── demo.py
│   │   ├── metrics.py
│   │   └── predict.py
│   ├── schemas/
│   │   ├── analysis.py
│   │   ├── common.py
│   │   └── metrics.py
│   ├── services/
│   │   ├── mock_service.py
│   │   ├── rate_limiter.py
│   │   └── upload_validation.py
│   ├── .env.example
│   ├── config.py
│   ├── main.py
│   ├── requirements.txt
│   └── start.py
├── docs/
│   ├── API_SPEC.md
│   ├── ARCHITECTURE.md
│   ├── DEPLOYMENT.md
│   ├── HOSTING.md
│   └── PRD.md
├── frontend/
│   ├── src/
│   │   ├── assets/synthetic-facial-sample.svg
│   │   ├── components/{common,results,ui,upload}/
│   │   ├── hooks/
│   │   ├── layouts/AppLayout.jsx
│   │   ├── lib/
│   │   ├── pages/
│   │   ├── services/apiClient.js
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── tests/frontend.test.mjs
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
├── tests/
│   ├── test_config.py
│   ├── test_hosted_demo.py
│   ├── test_main.py
│   ├── test_mock_service.py
│   ├── test_routes_and_validation.py
│   ├── test_schemas.py
│   └── test_static_serving_and_spa.py
├── .dockerignore
├── .gitignore
├── .node-version
├── AGENTS.md
├── Dockerfile
├── README.md
├── SECURITY.md
├── TASKS.md
└── render.yaml
```

---

## Local Installation and Usage

### Prerequisites
- **Python 3.13+**
- **Node.js 24+** (`.node-version`: `24.22.3`) and **npm**
- **Git**

### 1. Clone and Select Branch
```powershell
git clone https://github.com/Tanmay-Bhatnagar22/Explainable-Autism-Detection.git
cd Explainable-Autism-Detection
git checkout deployment/render
```

### 2. Backend Setup
**Windows PowerShell:**
```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
```
**macOS / Linux:**
```bash
python3 -m venv backend/.venv
./backend/.venv/bin/python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
```

### 3. Frontend Setup
```powershell
cd frontend
npm ci
cd ..
```

### 4. Start the Application Locally
**Terminal 1 — Backend (`127.0.0.1:8000`):**
```powershell
# Windows PowerShell (from repository root)
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# macOS / Linux
./backend/.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — Frontend (`127.0.0.1:5173`):**
```powershell
cd frontend
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173` in your browser. FastAPI OpenAPI docs are available locally at `http://127.0.0.1:8000/docs`.

---

## Docker Usage

### Prerequisites
- Docker CLI / Docker Desktop (`linux/amd64` support)

### Build and Run Locally (Loopback-Only, Hosted Mock Profile)
```powershell
# Build the multi-stage image
docker build --platform linux/amd64 -t explainable-autism-detection:0.1.0 .

# Run bound strictly to localhost with hosted mock-only configuration
docker run --rm -d --name ead-local -p 127.0.0.1:10000:10000 `
  -e APP_ENV=hosted -e MODEL_MODE=mock -e DEBUG=false -e HOST=0.0.0.0 -e PORT=10000 `
  explainable-autism-detection:0.1.0
```
Open `http://127.0.0.1:10000` to access the compiled React SPA served directly by FastAPI (with arbitrary uploads disabled).

Stop and remove the container:
```powershell
docker stop ead-local
```
*(Because `--rm` is specified, stopping the container automatically removes it.)*

---

## API Overview

| Method | Path | Purpose | Hosted (`APP_ENV=hosted`) |
|---|---|---|---|
| `GET` | `/api/health` | Process health check (`{"status":"ok"}`) | Available |
| `GET` | `/api/models/status` | Mode, explainability flags, `uploads_allowed`, `sample_demo_available` | Available |
| `POST` | `/api/demo/facial` | Bodyless synthetic facial emotion mock demonstration | Available (rate-limited) |
| `POST` | `/api/demo/behavioral` | Bodyless synthetic behavioural mock demonstration | Available (rate-limited) |
| `POST` | `/api/predict/facial` | Multipart JPEG/PNG upload validation + fixed mock output | Blocked (`403 UPLOADS_DISABLED`) |
| `POST` | `/api/predict/behavioral` | Multipart MP4 upload validation + fixed mock output | Blocked (`403 UPLOADS_DISABLED`) |
| `GET` | `/api/metrics` | Saved reference-notebook evaluation metrics | Available |

In hosted mode, `POST`/`PUT`/`PATCH` requests to `/api/predict/*` are intercepted by `HostedUploadPolicyMiddleware` and return HTTP `403` (`{"error":{"code":"UPLOADS_DISABLED","message":"..."}}`) before multipart parsing. See [docs/API_SPEC.md](docs/API_SPEC.md) for full request/response schemas and error codes.

---

## Testing and Verification

### Automated Test Commands
```powershell
# Backend test suite & dependency check (from repository root)
.\backend\.venv\Scripts\python.exe -m pytest -v
.\backend\.venv\Scripts\python.exe -m pip check

# Frontend unit tests & production build (from frontend/)
npm test
npm run build
```

### Recorded Verification Results (v0.1.0, November 29, 2026)
- **Backend `pytest`:** `126 passed` (1 pre-existing `StarletteDeprecationWarning` on `httpx`/`httpx2` in `fastapi.testclient`).
- **Frontend `node --test`:** `7 passed` (API contract validation, capability fail-closed checks, bodyless demo requests, and client media validation).
- **Frontend production build:** `npm run build` (`vite v6.4.6`) succeeded cleanly.
- **Python dependency consistency:** `pip check` reported `No broken requirements found.`
- **Local container verification:** Verified non-root `appuser` execution, absence of `pip`/`ensurepip`/`node`, `50.91 MiB` RAM usage under basic test conditions, and ~150 MB container content size reported by Docker Scout.
- **Public API & browser acceptance:** Passed on `https://explainable-autism-detection.onrender.com` after initial deployment (`eada760`).

*(Note: Recorded test and container metrics reflect verification runs completed during the v0.1.0 release cycle rather than continuous CI execution.)*

---

## Deployment

The application is deployed as a single Docker web service on **Render** (`Free` plan) using the root [render.yaml](render.yaml) Blueprint:

- **Live URL:** https://explainable-autism-detection.onrender.com
- **Deployment Branch:** `deployment/render`
- **Initial Deployed Commit:** `eada760`
- **Recorded Deployment Duration:** 1 minute and 14 seconds
- **Auto-Deploy:** Disabled (`autoDeployTrigger: "off"`)
- **Health Check:** `/api/models/status`

Render builds and hosts the container remotely from the repository; no local Docker daemon is required to keep the hosted service online. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md), [docs/HOSTING.md](docs/HOSTING.md), and [render.yaml](render.yaml).

---

## Current Limitations

- **Mock-only inference:** `MODEL_MODE=mock` only; `live` fails closed.
- **No trained production models:** No model weights or live inference pipelines are loaded.
- **No clinical validation:** Outputs are not clinically validated or intended for medical use.
- **No active Grad-CAM:** Facial explainability is marked unavailable rather than fabricated.
- **Illustrative temporal attention:** Behavioural frame weights are static example values.
- **No multimodal fusion:** Facial and behavioural branches are independent; no combined risk score exists.
- **Deferred builder vulnerability remediation:** `esbuild` (`frontend-builder`) and `pip` (`backend-builder`) scan findings remain unresolved in discarded build stages.
- **Pending licensing & supply-chain reviews:** Formal third-party license audit, SBOM generation, and provenance attestations are pending.
- **Free-tier cold starts:** Render Free plan services spin down on inactivity, causing cold-start latency.
- **No sustained-load benchmark:** Only basic functional and single-user resource checks (`50.91 MiB` RAM) have been performed.

---

## Future Roadmap (Planned / Proposed)

- **Validated model integration (Proposed):** Connect verified inference services only after provider contracts, retention policies, and privacy gates in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) are met.
- **Ethical dataset governance (Planned):** Establish IRB/consent-aligned data governance before any non-synthetic media handling.
- **Real model explainability (Planned):** Implement genuine Grad-CAM and model-derived temporal attention when live inference is approved.
- **Model performance & bias evaluation (Planned):** Conduct independent cross-demographic evaluation and calibration studies.
- **Multimodal research (Proposed):** Investigate validated fusion strategies without assuming combined clinical utility prematurely.
- **Further security hardening (Planned):** Add trusted reverse-proxy header configuration, ingress rate limiting, and sandboxed media decoders if public uploads are ever introduced.
- **Supply-chain provenance & SBOMs (Planned):** Generate signed SBOMs and build provenance attestations.
- **Accessibility & performance improvements (Planned):** Conduct full WCAG 2.1 AA audit and code-split Recharts bundles.

---

## Documentation Index

- [docs/PRD.md](docs/PRD.md) — Product requirements and mock-first scope boundaries
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — System layout, runtime boundaries, and source notebook mapping
- [docs/API_SPEC.md](docs/API_SPEC.md) — Endpoint contracts, schemas, and error envelopes
- [docs/HOSTING.md](docs/HOSTING.md) — Local vs. hosted configuration and readiness notes
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — Render Blueprint deployment guide and scan summary
- [SECURITY.md](SECURITY.md) — Threat model, implemented controls, and data handling policy
- [TASKS.md](TASKS.md) — Implementation tracker and milestone evidence log
- [AGENTS.md](AGENTS.md) — AI coding agent protocol and engineering constraints

---

## Contributing and Security Reporting

- **Development workflow:** Follow the engineering constraints and working protocol in [AGENTS.md](AGENTS.md) and review [TASKS.md](TASKS.md) before proposing changes.
- **Security & privacy:** Review [SECURITY.md](SECURITY.md) before modifying upload, configuration, or container settings. Never commit credentials, `.env` files, or real children's media. Report security issues through the repository's standard GitHub repository channels rather than publishing sensitive details in issues.

---

## License

This repository's source code and documentation are licensed under the **Apache License 2.0** (`SPDX-License-Identifier: Apache-2.0`). See [LICENSE](LICENSE) for the full license text (`Copyright 2026 Explainable-Autism-Detection Contributors`).

- **Third-party components:** All third-party libraries, container base-image packages, and build dependencies retain their original licenses and copyright notices.
- **External assets & research artifacts:** The Apache 2.0 license on this repository does not apply to third-party datasets, external model weights, or external media assets unless their respective licenses explicitly permit it.
- **Non-clinical disclaimer:** Licensing under Apache 2.0 does not alter the academic, non-clinical, mock-only status of this prototype; outputs remain simulated and are not intended for medical diagnosis or screening.
