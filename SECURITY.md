# Security and privacy policy — local research MVP

## Scope and threat model
Untrusted uploads, malformed media, oversized requests, decoder resource exhaustion, path traversal, secret exposure, unauthorized access to local proxy, misleading medical outputs and leakage of children's sensitive media. This is a local demo, not a clinical system. Public deployment and real child data processing are not approved.

## Mandatory controls
| Control | Implementation / verification |
|---|---|
| Local access | Bind backend and frontend to loopback; no tunnels/public deployment. Use Vite proxy; if CORS needed, allow exact local origins only, not wildcard. |
| Size limits | Enforce total request cap at ingress/ASGI before multipart buffering and per-file cap while reading; 5 MiB JPEG/PNG, 25 MiB MP4 plus 64 KiB multipart overhead allowance. Do not trust Content-Length alone. |
| Media validation | Allowlist formats, inspect signatures and decode with maintained libraries; reject corrupt/empty files, mismatched types, image >16 million pixels, video >30 s, video >4096×4096 (or >16 million pixels), or unverifiable duration. Bound video probing to 5 frames; fail closed. MP4 `ftyp` header inspection, OpenCV metadata validation, and 5-frame probing do not establish full video integrity; stronger decoder isolation and full validation are required before production deployment. |
| File handling | Ignore user filenames for filesystem paths; use generated temp names if necessary, close handles and delete in finally including on errors. No permanent uploads, base64 media in logs, or public file serving. |
| Credentials | Backend environment only; `.env` ignored, `.env.example` placeholders. Never use VITE_ secrets. Rotate compromised keys with provider. |
| Network | No outbound calls in mock. Live stub disabled; future fixed HTTPS provider endpoint, certificate verification, timeouts and bounded retries; no redirects to arbitrary hosts. |
| Errors/logging | Sanitized error envelope, minimal logs (route/status/request ID only); no media, filenames, tokens, paths, provider payloads or stack traces in responses. |
| UI integrity | Persistent Demo Mode and per-result mock warning. No clinical diagnosis or risk scores, no heatmaps presented as genuine. No silent fallback. |
| Dependencies | Pin tested versions; inspect vulnerabilities with appropriate ecosystem audit tools; fix or document unresolved findings. |

Proposed size/duration limits are engineering defaults, not claims about notebook or provider limits. Optional local rate limiting/concurrency controls if time permits; public service would require authentication, authorization, abuse prevention and a separate security review.

## Data handling
Use synthetic or authorized non-identifying samples; no real children's media in MVP. Local preview object URLs revoked after use. No database, analytics, cookies for tracking, external telemetry, or media persistence. Temporary files may exist during validation; cleanup cannot guarantee forensic erasure from OS caches or crash artifacts. Never commit notebook until its saved outputs, embedded images, file names, paths, metadata and possible credentials have been reviewed and sanitized in a copy. Keep original unchanged. Verify dataset and notebook redistribution permissions; private repository does not replace consent.

## Git hygiene
Ignore `.env`, `.env.*` except `.env.example`, `.venv/`, `node_modules/`, `dist/`, `__pycache__/`, `.pytest_cache/`, `*.pt`, `*.pth`, `uploads/`, `datasets/`, `*.log`. Review staged diff and history before publishing. Do not add private samples or original notebook by default. If a secret leaks, revoke/rotate it first, then review and remediate history with owner approval.

## Verification and reporting
Test malformed files, extension/MIME mismatch, oversized/chunked uploads, path-like filenames, empty media, cleanup after failure, CORS, mode enforcement, absence of outbound calls and secret leakage. Record actual results in TASKS. Report vulnerabilities privately to repository maintainers (contact to be supplied); do not post sensitive samples or credentials in issues. No claim of compliance, penetration-test completion or production readiness without evidence.

## Future live gate
Require valid provider contract, retention/processing policy, data permissions, appropriate consent and independent safety review before sending any personal media. Clinical use remains out of scope even if inference works.
