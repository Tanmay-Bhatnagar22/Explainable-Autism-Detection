# Two-day implementation tracker

Window: 28–29 November 2026. All implementation tasks initially unchecked; documentation package prepared, not yet accepted. Times are suggested effort, not guarantees. P0 is essential; P1 can be cut if schedule slips. Work sequentially and record actual evidence after each milestone.

## Day 1 — Foundation and working mock workflow (~6 hours)
### 1. Scope and repository (45 min)
- [ ] Review seven docs; confirm mock-only scope, project/repository name, local demonstration.
- [ ] Initialize private repo, directories, .gitignore, env template; review notebook before adding it.
- [ ] Scaffold frontend and Python virtual environment; pin dependencies and verify startup.
- [ ] Evidence: initial commit (if approved), startup commands and results.

### 2. Backend (2 hours)
- [ ] Implement typed fixtures and config; mock mode only, live stub unavailable.
- [ ] Implement health, status, metrics and prediction routes.
- [ ] Implement bounded upload validation, cleanup, error envelope and loopback configuration.
- [ ] Test valid/invalid uploads, fixture invariance and absence of outbound calls.
- [ ] Evidence: pytest output, Swagger or local request results.

### 3. Frontend foundation (2.5 hours)
- [ ] Configure Vite proxy, Tailwind, accessible layout/navigation and persistent Demo Mode notice.
- [ ] Build Home and two independent analysis pages; local image/video previews and upload components.
- [ ] Connect one vertical slice (facial upload -> backend -> labelled example result).
- [ ] Evidence: frontend build and local smoke test.

### 4. Buffer (45 min)
- [ ] Fix critical blockers; commit approved milestone. Do not troubleshoot unavailable external API.

## Day 2 — Integration and delivery (~8 hours)
### 5. Feature completion (2.5 hours)
- [ ] Connect behavioral route and six-class score chart.
- [ ] Add illustrative 16-frame attention chart, accessible text alternative, Grad-CAM unavailable state.
- [ ] Add Research page with source metrics/test sizes and limitations; About if time allows.
- [ ] Implement loading, error, reset, cancellation/stale response protection.

### 6. Verification and security (2 hours)
- [ ] Run backend tests and frontend production build; test both flows with synthetic samples.
- [ ] Check oversize, corrupt, empty, unsupported, duration/dimension limits and network failure.
- [ ] Check mock labelling, score sums, no live calls, no persistence, no keys, no identifying data.
- [ ] Check desktop/mobile layouts and keyboard navigation.

### 7. Delivery (1.5 hours)
- [ ] Verify README setup from a clean checkout; record actual versions/commands.
- [ ] Capture screenshots using synthetic media; document known limitations and tests.
- [ ] Review staged files, commit/release only if authorized; rehearse local demo.

### 8. Buffer (2 hours)
- [ ] Resolve P0 defects; defer decorative UI, About page or extra charts if necessary.

## Deferred — not part of deadline
- [ ] Recover API access and documentation; verify provider contract and data handling.
- [ ] Implement real adapter only with approval; validate both model branches and explanations.
- [ ] Independent evaluation/clinical validation before any change to intended use.

## Progress log
| Date | Task | Status | Evidence / blocker |
|---|---|---|---|
| 2026-11-28 | Planning docs | Drafted | Seven Markdown files; implementation not started |
| 2026-11-28 | Live API | Blocked/deferred | User reports key not functioning |
| 2026-11-28 | Steps 3.3 & 3.4 (Backend config & FastAPI init) | Completed | `backend/config.py`, `backend/main.py`, `tests/test_config.py`, `tests/test_main.py`; `pytest -v` 30 passed (aligned MiB limits, status flags, and credential-safe errors) |
