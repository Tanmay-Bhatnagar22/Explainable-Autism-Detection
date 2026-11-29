# Render Deployment Guide

This document describes the Render Blueprint configuration (`render.yaml`) and operational boundaries for deploying **Explainable-Autism-Detection** as a single Docker-based web service.

---

## 1. Deployment Overview & Instructions

The root [render.yaml](file:///c:/Users/HP/.vscode/Explainable-Autism-Detection/render.yaml) defines a single Render web service:

- **Service name:** `explainable-autism-detection`
- **Service type / runtime:** `web` / `docker` (`./Dockerfile`, context `.`)
- **Plan:** `free`
- **Branch:** `deployment/render`
- **Health check path:** `/api/models/status`
- **Automatic deployment:** Disabled (`autoDeployTrigger: "off"`) — deployments must be triggered manually from the Render Dashboard after review.
- **Environment variables:**
  - `APP_ENV=hosted`
  - `MODEL_MODE=mock`
  - `DEBUG=false`
  - `HOST=0.0.0.0`
  - `PORT=10000`

### Steps to Deploy via Render Blueprint
1. Ensure all reviewed changes on `deployment/render` are committed and pushed to the remote repository.
2. In the Render Dashboard, choose **New + → Blueprint** and connect the repository.
3. Select the `deployment/render` branch and confirm `render.yaml` is detected.
4. Review the environment variables (`APP_ENV=hosted`, `MODEL_MODE=mock`, `DEBUG=false`, `HOST=0.0.0.0`, `PORT=10000`). Do **not** add `MODEL_API_URL` or `MODEL_API_KEY` (hosted startup fails closed if either is set).
5. Trigger the initial manual deploy and verify `/api/models/status` returns `200 OK` with `"mode": "mock"` and `"uploads_allowed": false`.

---

## 2. Synthetic-Only Demonstration & Non-Clinical Limitations

- The hosted deployment runs strictly in **Demo Mode (`MODEL_MODE=mock`)** with no live model inference, no external model API integration, and no GPU/PyTorch dependencies.
- Both facial emotion (`/api/demo/facial`) and behavioural (`/api/demo/behavioral`) endpoints return fixed simulated JSON fixtures (`is_simulated: true`) that are **not** derived from any media or user input.
- Facial emotion labels (`Natural`, `anger`, `fear`, `joy`, `sadness`, `surprise`) are model categories only and do not establish autism status. No combined multimodal fusion or clinical autism risk score is computed.
- This application is an academic research prototype and is **not** a medical device, screening service, or diagnostic tool.

---

## 3. Public Media Upload Restrictions

- In `APP_ENV=hosted`, `HostedUploadPolicyMiddleware` rejects all `POST`/`PUT`/`PATCH` requests to `/api/predict/*` (including trailing-slash and normalized path variants) with HTTP `403` (`UPLOADS_DISABLED`) at the ASGI layer before multipart parsing, temporary-file creation, Pillow/OpenCV decoding, or mock service execution.
- The frontend inspects `/api/models/status` (`uploads_allowed: false`), hides file uploaders, and presents locally bundled synthetic demonstration assets calling bodyless `/api/demo/facial` and `/api/demo/behavioral` endpoints (1024-byte body cap, `429 RATE_LIMITED` bounded in-memory limiter).

---

## 4. Container Security Scan & Residual Risk Summary

### Verified Docker Scout Scan Results
- **Production runtime image (`runtime` stage):** `0` critical, `0` high, `1` medium, `28` low findings.
- **Frontend builder stage (`frontend-builder`):** `4` critical and `30` high findings, attributed to `esbuild`'s embedded Go standard library (used only during `vite build` and discarded before the final runtime image).
- **Backend builder stage (`backend-builder`):** `6` high findings, attributed to `pip`'s vendor inventory (`msgpack`, `urllib3`, `setuptools` metadata; `pip` and `ensurepip` are removed from the final runtime filesystem).

### Deferred Builder Remediation & Policy Limitations
- **Builder remediation deferred:** Builder-stage findings (`esbuild` Go stdlib in `frontend-builder` and `pip` vendored packages in `backend-builder`) do not enter the final runtime filesystem; remediation of those build-time toolchains is deferred, and exploitability/residual risk acceptance remains pending formal sign-off.
- **Licensing and attestation policy limitations:** Container SBOM/provenance attestation and formal third-party license compliance review are not enforced by this Blueprint configuration and remain outside the scope of the free-tier research demo.

---

## 5. Free-Tier & Resource Characteristics

- **Verified local resource consumption:** `50.91 MiB` RAM under local container verification.
- **Render free-tier limitations:**
  - Free web services spin down after periods of inactivity, introducing cold-start latency on initial `/api/health`, `/api/models/status`, and `/api/metrics` requests (frontend `DEFAULT_TIMEOUT_MS` is `10s`).
  - Free-tier monthly active hours, CPU/memory quotas (`512 MiB` RAM), and ephemeral filesystem limits apply; no persistent storage, Redis, or database is used.
  - Because `BoundedDemoRateLimitMiddleware` keys on direct socket peer IP (`scope["client"][0]`) without trusting `X-Forwarded-For`, Render's shared reverse-proxy IP behaviour should be observed after deployment.
