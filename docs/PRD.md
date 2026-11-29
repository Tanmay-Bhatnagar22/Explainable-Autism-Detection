# Product requirements — Explainable Multimodal Deep Learning Framework for Early Autism Detection

Version: 0.1 | Target: 28–29 November 2026 | Status: implemented local mock-first MVP

## Purpose and boundaries
Build a local-first, responsive research demonstration around the supplied notebook. The current API key is not working and no checkpoints are available; the MVP must run entirely offline with respect to model inference. It is not a screening or diagnostic service. Mock outputs are fixed examples, unrelated to the uploaded media. Use synthetic or authorized non-identifying samples only.

## Research baseline
Source: `Explainable_Multimodal_Deep_Learning_Framework_for_Early_Autism_Detection(1).ipynb`; zero-based cell indices below refer to the original JSON cell order. Cells 394, 401–402, 404, 408–410 are the primary reference. The facial branch uses EfficientNet-B0, 512-dimensional embedding and six emotion labels: `Natural`, `anger`, `fear`, `joy`, `sadness`, `surprise`. The behavioral branch uses MobileNetV3-Small, BiLSTM and temporal attention, 16 frames, 128-dimensional embedding, class mapping 0=TD, 1=ASD. No validated fusion result is shown in the final summary. Grad-CAM model scaffolding exists (305–306), but usable heatmap inference is not established by the final demo.

| Experiment | Test size | Accuracy | Other metric |
|---|---:|---:|---|
| Facial | 900 | 41.33% | Macro F1 0.2689 |
| Behavioral with attention | 200 | 64% | ROC-AUC 0.7435 |
| Behavioral without attention | 200 | 54% | ROC-AUC 0.6613 |

These are saved notebook results, not reproduced or clinically validated. Behavioral ASD recall is 45.19% (cell 384); the data are from the OpenPose_ADOS anonymized dataset. Raw-video compatibility, external generalization, calibration and clinical utility are unverified. Emotion labels are not reliable indicators of internal emotions or autism.

## Users and experience
Primary audience: academic evaluators and developers demonstrating the research workflow. Not intended for parents or clinicians making decisions about individual children.

| Priority | Requirement | Acceptance criterion |
|---|---|---|
| P0 | Home | Clear research purpose, persistent demo notice, navigation to two independent branches |
| P0 | Facial page | JPEG/PNG selection, local preview, validation, fixed six-class example scores clearly unrelated to image |
| P0 | Behavioral page | MP4 selection, local preview, validation, fixed TD/ASD example scores and 16-point illustrative attention chart |
| P0 | Backend | Health, status, two mock prediction routes and static research metrics; no outbound inference requests |
| P0 | Error states | Loading, invalid input, network failure, reset/retry; no silent fallback |
| P0 | Privacy | No persistence, no real child uploads, no secrets in browser or Git |
| P1 | Research page | Exact saved metrics, test sizes, limitations, ablation comparison |
| P1 | Explainability | Attention example marked simulated; Grad-CAM unavailable message, no fabricated overlays |
| P1 | About | Architecture, research provenance, repository link once known |
| P1 | Responsive/accessibility | Keyboard operable, visible focus, readable labels, chart text alternative, desktop and mobile |

## Non-goals
No diagnosis, individual risk score, emotion-to-ASD mapping, fusion, real inference, retraining, authentication, database, medical reports, webcam, deployment to a public audience, or collection of personal information. Do not add features outside this scope without approval.

## Completion criteria
A fresh local checkout runs both apps using documented commands; validated sample uploads exercise mock endpoints; UI never represents mock output as analysis of a person; metrics are traceable to notebook; tests and manual smoke checks pass; private Git repository contains no secrets or sensitive media. Real inference is a separately gated future milestone, not part of this deadline.
