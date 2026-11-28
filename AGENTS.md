# AI coding agent instructions

## Mission
Deliver the local mock-first research web MVP by 29 November 2026. Read `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/API_SPEC.md`, `SECURITY.md`, and `TASKS.md` before writing code. The original notebook is the research source; inspect relevant cells when changing source-derived claims. All paths in these docs are proposed until implemented.

## Working protocol
1. Pick the next unchecked task only; state scope, files and acceptance criteria.
2. Implement the smallest coherent change. Do not rewrite unrelated code or add features.
3. Run relevant tests/build and report commands, actual results and any blockers. Never claim tests passed if not run.
4. Update TASKS with evidence, then stop for user review before the next milestone. Commit only when explicitly authorized; never push, publish, delete, or change visibility without approval.

## Non-negotiables
- `MODEL_MODE=mock` default; no outbound model requests, credential tests, retraining, downloads of weights, or live activation. Live adapter stub returns 503. No silent fallback.
- Fixed mock fixture independent of user input; visible Demo Mode and per-result explanation that outputs are not derived from media. No medical diagnosis, fusion score, fabricated Grad-CAM or individual risk interpretation. Facial emotion labels are model categories only.
- Preserve exact class keys and research metric provenance. Do not fabricate research findings or silently resolve discrepancies. Distinguish source facts from proposed implementation.
- Use synthetic/non-identifying authorized test media. No real child media, private datasets, keys, or uploads in repository, logs or fixtures. Review notebook outputs before commit.
- Keep credentials server-side and out of `VITE_` variables. Do not print, solicit or commit real keys. No external analytics or third-party uploads.
- Follow API_SPEC and SECURITY; do not weaken validation or invent provider contracts.

## Engineering style
React functional components; reusable upload/results/status components; accessible labels, keyboard focus, loading/error/empty states. FastAPI routers, typed Pydantic schemas, isolated services, explicit configuration; keep dependencies minimal. Use relative API paths, Vite proxy and local loopback. Prefer deterministic tests and readable code. Avoid broad refactors, excessive animation, unnecessary global state, database and auth. Pin installed dependency versions; never guess installed versions.

## Definition of done
Acceptance criteria met; focused tests and frontend build pass or failures documented; no sensitive data or network side effects; docs updated; changes reviewed. Report changed files, test output summary, unresolved risks and proposed next step. Treat this file as constraints, not permission to override user instructions.
