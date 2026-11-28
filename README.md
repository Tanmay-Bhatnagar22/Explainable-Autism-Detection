# Explainable Multimodal Deep Learning Framework for Early Autism Detection

**Status: planned local research demonstration — mock mode only.** This repository documentation is prepared from the supplied notebook; implementation, tests and screenshots are not yet complete. Hosted model API credentials are currently unavailable. This is not a diagnostic or screening tool.

## Overview
The research notebook explores two independent branches: facial emotion classification with EfficientNet-B0 and behavioral ASD/TD classification with MobileNetV3-Small, BiLSTM and temporal attention. The proposed web app demonstrates upload and preview workflows, fixed example scores, illustrative attention and saved research metrics. Mock outputs do not analyze the uploaded media. No combined risk score or validated fusion is provided.

| Notebook experiment | Test size | Accuracy | Additional metric |
|---|---:|---:|---|
| Facial emotion | 900 | 41.33% | Macro F1 0.2689 |
| Behavioral with attention | 200 | 64% | ROC-AUC 0.7435 |
| Behavioral without attention | 200 | 54% | ROC-AUC 0.6613 |

Source: original notebook cells 366, 384, 398, 401–402 (zero-based). Saved results only, not independently reproduced. ASD recall 45.19% in the behavioral evaluation; clinical validity, raw-video compatibility and generalization are unverified. Facial labels are not autism labels.

## Planned stack and features
React/Vite, Tailwind CSS, shadcn/ui, Lucide, Recharts; FastAPI/Pydantic, local media validation, deterministic JSON fixtures. No GPU, PyTorch, database or live model API needed for mock MVP. Planned pages: Home, Facial Analysis, Behavioral Analysis, Research and About (optional).

## Local setup (proposed commands; run after scaffolding)
Prerequisites: compatible Node.js/npm, Python, Git. Confirm and document tested versions during implementation. From repository root, create a virtual environment and install backend requirements once created:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

In a second terminal from root:

```powershell
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Use the Vite URL printed in terminal (normally http://localhost:5173). API docs normally at http://127.0.0.1:8000/docs. `npm ci` requires a committed lockfile; scaffold with `npm install` first if necessary. Backend `.env` must have `MODEL_MODE=mock`; leave API URL/key empty. These commands are a setup plan, not tested installation instructions yet. Update once files exist.

## Verification (after implementation)
Run `python -m pytest` from root with backend environment active and `npm run build` from frontend. Demonstrate both branches using synthetic non-identifying samples. Verify fixed outputs are clearly marked, invalid uploads fail, and there are no external calls. Record actual evidence in TASKS; no test result is claimed yet.

## Documentation
- [Requirements](docs/PRD.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Internal API contract](docs/API_SPEC.md)
- [Agent instructions](AGENTS.md)
- [Development tracker](TASKS.md)
- [Security and privacy](SECURITY.md)

## Source and future work
Research source: `Explainable_Multimodal_Deep_Learning_Framework_for_Early_Autism_Detection(1).ipynb`. The original notebook references external Colab checkpoints; they are not included here. Review notebook outputs and licensing before committing any copy. Live integration is deferred until API access, provider documentation and privacy conditions are verified. Grad-CAM is unavailable in the mock MVP. No real patient media should be uploaded. Team, repository URL and license are to be supplied by the owner; do not assume redistribution permission.
