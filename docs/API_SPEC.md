# Internal API specification

Version 0.1; implemented contract for local MVP, NOT documentation of the unavailable external API. Base `/api`; JSON responses, multipart uploads. No authentication needed for loopback-only demo. All score values are unit fractions, not percentages.

| Method | Path | Success | Purpose |
|---|---|---|---|
| GET | /api/health | 200 | Process health |
| GET | /api/models/status | 200 | Mode and capabilities (`uploads_allowed`, `sample_demo_available`) |
| POST | /api/predict/facial | 200 | Fixed facial example after validation (local only; `403 UPLOADS_DISABLED` in hosted mode) |
| POST | /api/predict/behavioral | 200 | Fixed behavioral example after validation (local only; `403 UPLOADS_DISABLED` in hosted mode) |
| POST | /api/demo/facial | 200 | Bodyless fixed facial demonstration (no upload; local and hosted) |
| POST | /api/demo/behavioral | 200 | Bodyless fixed behavioral demonstration (no upload; local and hosted) |
| GET | /api/metrics | 200 | Saved notebook evaluation |

Health: `{"status":"ok"}`. Status in local MVP: `{"mode":"mock","live_available":false,"facial_available":true,"behavioral_available":true,"gradcam_available":false,"attention_kind":"illustrative","uploads_allowed":true,"sample_demo_available":true}`. In hosted mode (`APP_ENV=hosted`/`production`), `uploads_allowed` is `false`. Here available means the respective demo route and validated mock fixture are operational (not a trained model); if a fixture fails validation, its flag reports `false`.

## Hosted Demonstration Endpoints (`/api/demo/facial`, `/api/demo/behavioral`)
Bodyless `POST` endpoints (`Content-Length: 0`, no media, no base64, no URLs). Any non-empty request body is rejected with `400 INVALID_REQUEST`; payloads exceeding `1024` bytes are rejected with `413 PAYLOAD_TOO_LARGE` before buffering. In hosted mode, a bounded in-memory rate limiter enforces `429 RATE_LIMITED` with `Retry-After`. Responses reuse the exact `FacialAnalysisResponse` and `BehavioralAnalysisResponse` schemas (`mode: "mock"`, `is_simulated: true`).

## Uploads
One multipart field `file` (extra fields or multiple files are rejected with `422`). JPEG/PNG max 5 MiB and 16 million pixels; MP4 max 25 MiB, 30 seconds, `4096×4096` (and 16 million pixels), plus `64 KiB` ASGI multipart overhead allowance. Validate actual decoded format, duration, and bounds server-side (`5`-frame OpenCV probe for MP4), not just declared MIME. Reject unsupported/unverifiable files; never interpret arbitrary raw video as supported by live model. Use fixed fixtures after validation. No upload ID or stored media URL. Preview stays local. Do not upload real children's media.

## Facial response (illustrative fixture)
```json
{"mode":"mock","is_simulated":true,"branch":"facial","message":"Fixed example; not derived from uploaded media.","prediction":"joy","scores":{"Natural":0.12,"anger":0.02,"fear":0.03,"joy":0.72,"sadness":0.04,"surprise":0.07},"model_score":0.72,"explanation":{"kind":"unavailable","reason":"Grad-CAM is not available in demo mode"}}
```

## Behavioral response (illustrative fixture)
```json
{"mode":"mock","is_simulated":true,"branch":"behavioral","message":"Fixed example; not derived from uploaded media.","prediction":"TD","scores":{"TD":0.6,"ASD":0.4},"model_score":0.6,"explanation":{"kind":"illustrative_attention","weights":[0.04,0.04,0.05,0.05,0.06,0.07,0.08,0.10,0.09,0.08,0.07,0.06,0.06,0.05,0.05,0.05]}}
```

Weights sum to 1; use frame indices 1–16 in chart, not timestamps or extracted frames. Scores sum to 1 (tolerance 1e-5), maximum matches prediction/model_score; finite values in [0,1]. No confidence-as-certainty or medical risk score. Display as example labels and scores only. No heatmap generated. Use discriminated schemas for explanations. Future live response must use `mode: live`, `is_simulated: false` only for verified actual inference; unavailable explanation must remain unavailable. Do not infer external contract.

## Metrics response
```json
{"source":"notebook_saved_outputs","independently_verified":false,"facial":{"test_size":900,"accuracy":0.41333333333333333,"macro_f1":0.2689333403470871},"behavioral":{"test_size":200,"accuracy":0.64,"roc_auc":0.7434895833333334,"asd_recall":0.4519},"behavioral_no_attention":{"test_size":200,"accuracy":0.54,"roc_auc":0.6612580128205129}}
```
Source cells 366, 384, 398, 401–402. Optional confusion matrices: facial ordered Natural, anger, fear, joy, sadness, surprise: `[[5,6,10,16,12,11],[11,43,0,13,3,10],[3,3,6,9,18,1],[30,36,15,256,50,33],[22,42,11,57,54,34],[2,12,6,28,24,8]]`; behavioral ordered TD, ASD: `[[81,15],[57,47]]` (385). Rows true, columns predicted.

## Errors
Consistent envelope `{"error":{"code":"UNSUPPORTED_MEDIA","message":"Choose a supported file."}}`. 400 corrupt/empty/unverifiable media or unexpected demo body; 403 `UPLOADS_DISABLED` when `/api/predict/*` is called in hosted mode; 413 oversized upload or demo payload; 415 unsupported format; 422 missing field or out-of-policy duration/dimensions; 429 `RATE_LIMITED` on hosted `/api/demo/*`; 503 live unavailable; 500 unexpected failure. Future upstream failures 502/504. Normalize FastAPI validation errors; never expose tracebacks, paths, credentials or upstream bodies. UI must clear stale results on new upload or failure, show retry/reset, and distinguish network failures from validation errors.

## Contract checks
Health/status/metrics schema; each fixture deterministic for different valid files; class mapping and sums; all invalid cases; no outbound network in mock; live unavailable returns 503; no private media in response/logs. No actual API call is required or authorized now.
