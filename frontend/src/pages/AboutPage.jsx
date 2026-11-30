import { ExternalLink, FlaskConical, Info, Layers, ShieldAlert } from "lucide-react";
import { Badge } from "../components/ui/Badge";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/Card";

const TECH_STACK = [
  { layer: "Frontend", items: "React 19, Vite 6, Tailwind CSS v4, React Router, Lucide Icons, Recharts" },
  { layer: "Backend", items: "FastAPI, Pydantic v2, Pydantic Settings, Uvicorn, Pillow, OpenCV Headless" },
  { layer: "Testing", items: "Pytest, FastAPI TestClient, HTTPX (local verification)" },
  {
    layer: "Runtime Mode",
    items: "Mock-only demonstration (local loopback uploads or hosted synthetic-sample mode); no database, auth, or cloud inference",
  },
];

export function AboutPage() {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <Badge variant="default">Project Overview</Badge>
        <h1 className="text-2xl font-bold text-[#0F172A]">
          Explainable Multimodal Deep Learning Framework for Early Autism Detection
        </h1>
        <p className="max-w-3xl text-sm leading-relaxed text-[#475569]">
          Local mock-first research web application demonstrating the workflow,
          architectural boundaries, and saved evaluation metrics of the reference
          multimodal deep learning notebook.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Info className="h-5 w-5 text-[#0F766E]" aria-hidden="true" />
              <CardTitle>Objective &amp; Methodology</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-3 text-sm leading-relaxed text-[#475569]">
            <p>
              The prototype demonstrates two separate analysis branches: facial
              emotion classification using EfficientNet-B0 (six emotion categories)
              and behavioural ASD/TD classification using MobileNetV3-Small,
              bidirectional LSTM layers, and temporal attention over 16 sampled
              frames.
            </p>
            <p>
              Because no validated multimodal fusion result is established in the
              reference notebook summary, both branches remain independent with no
              combined risk score.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <FlaskConical className="h-5 w-5 text-[#6366F1]" aria-hidden="true" />
              <CardTitle>Explainable AI Approach</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-3 text-sm leading-relaxed text-[#475569]">
            <p>
              In the behavioural branch, temporal softmax attention weights across
              16 frame indices are represented as explicitly labelled{" "}
              <code className="rounded bg-[#F1F5F9] px-1 py-0.5 text-xs">
                illustrative_attention
              </code>{" "}
              examples in Demo Mode.
            </p>
            <p>
              In the facial branch, Grad-CAM heatmaps are explicitly marked
              unavailable rather than fabricating visual overlays.
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Layers className="h-5 w-5 text-[#0F766E]" aria-hidden="true" />
            <CardTitle>Technology Stack &amp; Implementation Status</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            {TECH_STACK.map((entry) => (
              <div
                key={entry.layer}
                className="rounded-md border border-[#E2E8F0] bg-[#F8FAFC] p-3.5"
              >
                <p className="text-xs font-semibold uppercase tracking-wide text-[#64748B]">
                  {entry.layer}
                </p>
                <p className="mt-1 text-sm text-[#0F172A]">{entry.items}</p>
              </div>
            ))}
          </div>

          <div className="rounded-md border border-[#E2E8F0] bg-white p-4 text-sm text-[#475569]">
            <p className="font-medium text-[#0F172A]">
              Current Status: Mock-First Research MVP (Live Integration Deferred)
            </p>
            <p className="mt-1">
              Real hosted model API integration is deferred until provider
              documentation, valid credentials, data-handling permissions, and
              independent privacy/safety reviews are verified.
            </p>
            <p className="mt-3">
              Repository:{" "}
              <a
                href="https://github.com/Tanmay-Bhatnagar22/Explainable-Autism-Detection"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 font-medium text-[#0F766E] hover:underline"
              >
                <span>Tanmay-Bhatnagar22/Explainable-Autism-Detection</span>
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
              </a>
            </p>
          </div>
        </CardContent>
      </Card>

      <Card className="border-[#FDE68A] bg-[#FFFBEB]">
        <CardContent className="flex items-start gap-3 p-5 text-sm text-[#78350F]">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[#B45309]" aria-hidden="true" />
          <div className="space-y-1">
            <p className="font-semibold">Medical &amp; Privacy Disclaimer</p>
            <p>
              This software is an academic prototype only. It is not a medical
              device, screening service, or diagnostic tool. Do not upload real
              children&apos;s photographs or videos.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
