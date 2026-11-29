# Two-day implementation tracker

Window: 28–29 November 2026. All implementation tasks initially unchecked; documentation package prepared, not yet accepted. Times are suggested effort, not guarantees. P0 is essential; P1 can be cut if schedule slips. Work sequentially and record actual evidence after each milestone.

## Day 1 — Foundation and working mock workflow (~6 hours)
### 1. Scope and repository (45 min)
- [x] Review seven docs; confirm mock-only scope, project/repository name, local demonstration.
- [x] Initialize private repo, directories, .gitignore, env template; review notebook before adding it.
- [x] Scaffold frontend and Python virtual environment; pin dependencies and verify startup.
- [x] Evidence: initial commit (if approved), startup commands and results.

### 2. Backend (2 hours)
- [x] Implement typed fixtures and config; mock mode only, live stub unavailable.
- [x] Implement health, status, metrics and prediction routes.
- [x] Implement bounded upload validation, cleanup, error envelope and loopback configuration.
- [x] Test valid/invalid uploads, fixture invariance and absence of outbound calls.
- [x] Evidence: pytest output, Swagger or local request results.

### 3. Frontend foundation (2.5 hours)
- [x] Configure Vite proxy, Tailwind, accessible layout/navigation and persistent Demo Mode notice.
- [x] Build Home and two independent analysis pages; local image/video previews and upload components.
- [x] Connect one vertical slice (facial upload -> backend -> labelled example result).
- [x] Evidence: frontend build and local smoke test.

### 4. Buffer (45 min)
- [ ] Fix critical blockers; commit approved milestone. Do not troubleshoot unavailable external API.

## Day 2 — Integration and delivery (~8 hours)
### 5. Feature completion (2.5 hours)
- [x] Connect behavioral route and six-class score chart.
- [x] Add illustrative 16-frame attention chart, accessible text alternative, Grad-CAM unavailable state.
- [x] Add Research page with source metrics/test sizes and limitations; About if time allows.
- [x] Implement loading, error, reset, cancellation/stale response protection.

### 6. Verification and security (2 hours)
- [x] Run backend tests and frontend production build; test both flows with synthetic samples.
- [x] Check oversize, corrupt, empty, unsupported, duration/dimension limits and network failure.
- [x] Check mock labelling, score sums, no live calls, no persistence, no keys, no identifying data.
- [x] Check desktop/mobile layouts and keyboard navigation.

### 7. Delivery (1.5 hours)
- [x] Update README setup, actual versions/commands, known limitations, and test results.
- [x] Complete owner-performed manual browser verification across all routes and workflows.
- [ ] Review staged files and commit when explicitly authorized.

### 8. Buffer (2 hours)
- [x] Resolve P0 defects and document non-blocking usability limitations.

## Deferred — not part of deadline
- [ ] Recover API access and documentation; verify provider contract and data handling.
- [ ] Implement real adapter only with approval; validate both model branches and explanations.
- [ ] Independent evaluation/clinical validation before any change to intended use.
- [ ] Cloud hosting preparation and deployment (see `docs/HOSTING.md`).

## Progress log
| Date | Task | Status | Evidence / blocker |
|---|---|---|---|
| 2026-11-28 | Planning docs | Drafted | Seven Markdown files; implementation not started |
| 2026-11-28 | Live API | Blocked/deferred | User reports key not functioning |
| 2026-11-28 | Steps 3.3 & 3.4 (Backend config & FastAPI init) | Completed | `backend/config.py`, `backend/main.py`, `tests/test_config.py`, `tests/test_main.py`; `pytest -v` 30 passed (aligned MiB limits, status flags, and credential-safe errors) |
| 2026-11-28 | Steps 3.5 & 3.6 (Schemas, fixtures & mock service) | Completed | `backend/schemas/`, `backend/mocks/`, `backend/services/mock_service.py`, `tests/test_schemas.py`, `tests/test_mock_service.py`; `pytest -v` 47 passed |
| 2026-11-28 | Steps 3.7 & 3.8 (Routes & bounded upload validation) | Completed | `backend/routes/`, `backend/services/upload_validation.py`, `backend/main.py`, `tests/test_routes_and_validation.py`; `pytest -v` 63 passed |
| 2026-11-28 | Step 3.9 (Final backend integration & verification) | Completed | OpenAPI upload/error metadata, security audit, live `127.0.0.1` HTTP probe, `pip check` clean, `pytest -v` 67 passed |
| 2026-11-28 | Phase 4 (Frontend foundation, Steps 4.1–4.7) | Completed | React + Vite + Tailwind v4 + Router + API client + layout/placeholder pages; `npm run build` clean, Vite proxy verified, `pytest -q` 67 passed |
| 2026-11-28 | Phase 5 (Core pages & upload components) | Completed | `HomePage`, `FacialPage`, `BehavioralPage`, `ResearchPage`, `AboutPage`, `MediaUpload`, `useMediaUpload`, `mediaValidation.js`; `npm run build` clean, JS validation checks passed, `pytest -q` 67 passed |
| 2026-11-28 | Phases 6 & 7 (Results visualization & integration) | Completed (browser UI pending) | `apiClient.js`, `useAnalysisRequest.js`, `useResearchMetrics.js`, Recharts attention & ablation charts, `FacialPage`/`BehavioralPage`/`ResearchPage`/`HomePage` wired; `npm run build` clean, proxy E2E HTTP OK, `pytest -q` 67 passed; live Chrome DevTools unavailable |
| 2026-11-28 | Phase 8 (Security, privacy & QA) | Automated/HTTP verified; browser UI pending | Fixed `apiClient.js` score/prediction consistency & hook unmount/stale guards; `frontend/tests/frontend.test.mjs` 5 passed; `npm audit` 0 vulns; `pip check` clean; `pytest` 67 passed; live browser checks pending manual QA |
| 2026-11-29 | Phase 9 (Final documentation & hygiene) | Completed | Reconciled `README.md`, `SECURITY.md`, `docs/{PRD,ARCHITECTURE,API_SPEC}.md`; added `docs/HOSTING.md`; recorded owner-performed manual browser verification; `npm test` 5 passed, `npm run build` clean, `pytest` 67 passed, `pip check` clean |
