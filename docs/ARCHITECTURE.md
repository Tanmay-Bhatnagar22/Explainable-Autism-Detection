# Architecture

Status: implemented local mock-first modular monorepo (Phases 1–8). The original notebook is evidence, not a runtime dependency.

## Stack
React + Vite (JavaScript), Tailwind CSS, shadcn/ui where useful, Lucide React, Recharts; FastAPI, Pydantic, Uvicorn, python-multipart, Pillow and optional OpenCV headless for bounded media validation; pytest and HTTPX for tests. HTTPX for future live adapter only. No PyTorch, GPU, database or cloud dependency for MVP. Pin versions after installation and keep lockfiles. Use system-compatible current stable dependencies; versions are not verified here.

## Runtime boundaries
Browser -> FastAPI -> (local: Vite dev proxy + upload validation -> mock service; hosted: FastAPI serves compiled `frontend/dist` + SPA fallback with security headers, `/api/predict/*` blocked `403 UPLOADS_DISABLED` at ASGI middleware, `/api/demo/*` bodyless -> mock service) -> response schemas -> browser. Research metrics are a static, separately sourced fixture. No request reaches the external model in mock mode. Live service is an explicit unimplemented adapter returning 503 until verified; never silently fall back. Backend listens on loopback locally and `0.0.0.0:$PORT` via `python -m backend.start` in hosted profile.

## Implemented layout
```text
Explainable-Autism-Detection/
  frontend/
    src/
      components/{common,results,ui,upload}/
      hooks/{useAnalysisRequest.js,useBackendStatus.js,useMediaUpload.js,useResearchMetrics.js}
      layouts/AppLayout.jsx
      lib/{mediaValidation.js,utils.js}
      pages/{AboutPage.jsx,BehavioralPage.jsx,FacialPage.jsx,HomePage.jsx,NotFoundPage.jsx,ResearchPage.jsx}
      services/apiClient.js
      App.jsx
      index.css
      main.jsx
    tests/frontend.test.mjs
    index.html
    package.json
    package-lock.json
    vite.config.js
  backend/
    main.py
    config.py
    routes/{metrics.py,predict.py}
    schemas/{analysis.py,common.py,metrics.py}
    services/{mock_service.py,upload_validation.py}
    mocks/{facial_response.json,behavioral_response.json,research_metrics.json}
    requirements.txt
    .env.example
  tests/{test_config.py,test_main.py,test_mock_service.py,test_routes_and_validation.py,test_schemas.py}
  docs/{PRD.md,ARCHITECTURE.md,API_SPEC.md,HOSTING.md}
  AGENTS.md
  TASKS.md
  SECURITY.md
  README.md
  .gitignore
```

## Responsibilities
Frontend owns local object-URL previews (revoke when replaced/unmounted), file picker, responsive UI, explicit mode and error state. Backend owns authoritative validation, typed contract, mode selection and sanitized errors. Mock service returns deterministic fixtures independent of bytes; no labels inferred from filenames, pixels or metadata. Keep metrics separate from mock prediction examples. Avoid passing media to chart components or logging it. Use temporary storage only if validation needs it; always close/delete.

## Source mapping
Notebook cells 404 and 409 establish class order; 394 and 401 establish architectures and metrics. Facial input RGB 224×224 normalized with ImageNet mean/std, EfficientNet feature 1280 -> embedding 512. Behavioral cells 196/209 and 230/331 show 16 sampled frames at 224×224 -> MobileNet feature width 576 -> two-layer bidirectional LSTM hidden 128 -> temporal softmax attention -> embedding 128 -> two classes. Checkpoints referenced: `/content/facial_classifier_best.pt`, `/content/behavioral_1000_model_best.pt`. Do not assume they exist locally. Cells 366,384–385,398,401–402 support performance displays. Grad-CAM scaffolding at 305–306 is not proof of deployed explanations. No validated fusion output in final results.

## Configuration
Backend `.env.example`: `MODEL_MODE=mock`, `MODEL_API_URL=`, `MODEL_API_KEY=`, `MAX_IMAGE_SIZE_MB=5`, `MAX_VIDEO_SIZE_MB=25`, `MAX_VIDEO_DURATION_SECONDS=30` (where `MAX_IMAGE_SIZE_MB` and `MAX_VIDEO_SIZE_MB` are interpreted as MiB: `5242880` and `26214400` bytes). Implemented upload bounds: 64 KiB multipart overhead allowance, 16 million pixels max for JPEG/PNG, 4096×4096 (and 16 million pixels) max for MP4, and 5-frame bounded OpenCV probe. Note: MP4 `ftyp` header inspection, OpenCV metadata validation, and 5-frame probing do not establish full video integrity; stronger decoder isolation and full validation are required before production deployment. Proposed limits (not model constraints). Bind to 127.0.0.1. Reject unknown modes; live mode stays unavailable until approved. Never use `VITE_` for secrets. No outbound URL controlled by user input.

## Future integration gate
Obtain provider documentation, valid credentials, supported model branches, input formats (especially anonymized/pose vs raw video), authentication, response schema, limits, retention policy and permission for processing. Test authorized samples; verify class order, score semantics and genuine explanation availability. Map external responses to internal schema; do not invent missing fields. Enable live only after privacy/security review and explicit user approval. No real data sent before then.
