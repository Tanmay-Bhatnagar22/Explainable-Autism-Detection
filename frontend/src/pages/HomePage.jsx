import { Link } from "react-router-dom";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  BarChart3,
  FlaskConical,
  Info,
  Layers,
  Loader2,
  RefreshCw,
  ShieldAlert,
  Smile,
} from "lucide-react";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/Card";
import { useResearchMetrics } from "../hooks/useResearchMetrics";

export function HomePage() {
  const { status: metricsStatus, metrics, error: metricsError, retry } = useResearchMetrics();

  return (
    <div className="space-y-8">
      <section className="rounded-xl border border-[#E2E8F0] bg-white p-6 shadow-xs sm:p-8">
        <div className="max-w-3xl space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="primary">
              <FlaskConical className="h-3 w-3" aria-hidden="true" />
              <span>Local Research Prototype · Demo Mode</span>
            </Badge>
            <Badge variant="default">Mock Inference Only</Badge>
          </div>

          <h1 className="text-2xl font-bold tracking-tight text-[#0F172A] sm:text-3xl">
            Explainable Multimodal Deep Learning Framework for Early Autism Detection
          </h1>

          <p className="text-sm leading-relaxed text-[#475569] sm:text-base">
            An academic research demonstration exploring two independent deep
            learning branches—facial emotion classification and behavioural
            movement analysis—without claiming clinical diagnosis or validated
            multimodal fusion. All backend inference is simulated in Demo Mode.
          </p>

          <div className="flex flex-wrap gap-3 pt-2">
            <Link to="/facial">
              <Button variant="primary" size="lg">
                <Smile className="h-4 w-4" aria-hidden="true" />
                <span>Facial Emotion Workspace</span>
              </Button>
            </Link>
            <Link to="/behavioral">
              <Button variant="secondary" size="lg">
                <Activity className="h-4 w-4" aria-hidden="true" />
                <span>Behavioural Analysis Workspace</span>
              </Button>
            </Link>
          </div>
        </div>
      </section>

      <section aria-label="Independent analysis modules" className="grid gap-6 md:grid-cols-2">
        <Card className="flex flex-col justify-between">
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#CCFBF1] text-[#0F766E]">
                <Smile className="h-5 w-5" aria-hidden="true" />
              </span>
              <Badge variant="accent">EfficientNet-B0 · 6 Classes</Badge>
            </div>
            <CardTitle className="pt-2 text-lg">Facial Emotion Branch</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-1 flex-col justify-between gap-4">
            <div className="space-y-2 text-sm text-[#475569]">
              <p>
                Accepts JPEG/PNG images (up to 5 MiB, 16 MP) for local preview and
                returns a fixed six-class emotion demonstration: Natural, anger,
                fear, joy, sadness, and surprise.
              </p>
              <p className="text-xs text-[#64748B]">
                Important: Facial emotion categories are model outputs only and are
                not autism labels. Grad-CAM heatmaps are unavailable in demo mode.
              </p>
            </div>
            <Link
              to="/facial"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-[#0F766E] hover:text-[#0D655E]"
            >
              <span>Open Facial Workspace</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </CardContent>
        </Card>

        <Card className="flex flex-col justify-between">
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#EEF2FF] text-[#6366F1]">
                <Activity className="h-5 w-5" aria-hidden="true" />
              </span>
              <Badge variant="accent">MobileNetV3 + BiLSTM + Attention</Badge>
            </div>
            <CardTitle className="pt-2 text-lg">Behavioural Branch</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-1 flex-col justify-between gap-4">
            <div className="space-y-2 text-sm text-[#475569]">
              <p>
                Accepts MP4 videos (up to 25 MiB, 30 seconds) for local preview and
                demonstrates TD / ASD classification with 16-frame illustrative
                temporal attention weights.
              </p>
              <p className="text-xs text-[#64748B]">
                Important: Reference notebook training used anonymized OpenPose_ADOS
                data; raw-video generalization and clinical utility remain unverified.
              </p>
            </div>
            <Link
              to="/behavioral"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-[#0F766E] hover:text-[#0D655E]"
            >
              <span>Open Behavioural Workspace</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </CardContent>
        </Card>
      </section>

      <section aria-label="Methodology overview" className="grid gap-6 lg:grid-cols-5">
        <Card className="lg:col-span-2">
          <CardHeader>
            <div className="flex items-center gap-2">
              <Layers className="h-5 w-5 text-[#0F766E]" aria-hidden="true" />
              <CardTitle>Independent Branch Architecture</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-[#475569]">
            <p>
              The prototype keeps the facial and behavioural branches strictly
              separate. No combined multimodal fusion score or overall autism
              risk score is computed.
            </p>
            <p>
              Uploaded media is previewed in browser memory via revocable object
              URLs, validated server-side in bounded memory/temp storage, and
              never persisted.
            </p>
            <div className="flex flex-wrap gap-3 pt-1">
              <Link
                to="/research"
                className="inline-flex items-center gap-1 text-sm font-medium text-[#0F766E] hover:text-[#0D655E]"
              >
                <BarChart3 className="h-4 w-4" aria-hidden="true" />
                <span>View Research &amp; Metrics</span>
              </Link>
              <Link
                to="/about"
                className="inline-flex items-center gap-1 text-sm font-medium text-[#475569] hover:text-[#0F172A]"
              >
                <Info className="h-4 w-4" aria-hidden="true" />
                <span>About &amp; Stack</span>
              </Link>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-3">
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <CardTitle>Notebook-Reported Evaluation Summary</CardTitle>
              <Badge variant="default">GET /api/metrics</Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            {metricsStatus === "loading" && (
              <div className="flex items-center gap-2 py-6 text-sm text-[#475569]">
                <Loader2 className="h-4 w-4 animate-spin text-[#0F766E]" aria-hidden="true" />
                <span>Loading saved notebook metrics…</span>
              </div>
            )}

            {metricsStatus === "error" && (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-[#FECACA] bg-[#FEF2F2] p-3 text-xs text-[#991B1B]">
                <div className="flex items-center gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{metricsError}</span>
                </div>
                <Button variant="secondary" size="sm" onClick={retry}>
                  <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Retry</span>
                </Button>
              </div>
            )}

            {metricsStatus === "success" && metrics && (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E2E8F0] text-xs uppercase text-[#64748B]">
                      <th className="py-2 pr-4 font-medium">Notebook Experiment</th>
                      <th className="py-2 pr-4 font-medium">Test Size</th>
                      <th className="py-2 pr-4 font-medium">Accuracy</th>
                      <th className="py-2 font-medium">Additional Metric</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F1F5F9]">
                    <tr>
                      <td className="py-2.5 pr-4 font-medium text-[#0F172A]">
                        Facial emotion (EfficientNet-B0)
                      </td>
                      <td className="py-2.5 pr-4 text-[#475569]">
                        {metrics.facial.test_size}
                      </td>
                      <td className="py-2.5 pr-4 tabular-nums text-[#0F172A]">
                        {(metrics.facial.accuracy * 100).toFixed(2)}%
                      </td>
                      <td className="py-2.5 tabular-nums text-[#475569]">
                        Macro F1 {metrics.facial.macro_f1.toFixed(4)}
                      </td>
                    </tr>
                    <tr>
                      <td className="py-2.5 pr-4 font-medium text-[#0F172A]">
                        Behavioral with temporal attention
                      </td>
                      <td className="py-2.5 pr-4 text-[#475569]">
                        {metrics.behavioral.test_size}
                      </td>
                      <td className="py-2.5 pr-4 tabular-nums text-[#0F172A]">
                        {(metrics.behavioral.accuracy * 100).toFixed(2)}%
                      </td>
                      <td className="py-2.5 tabular-nums text-[#475569]">
                        ROC-AUC {metrics.behavioral.roc_auc.toFixed(4)} · ASD recall{" "}
                        {(metrics.behavioral.asd_recall * 100).toFixed(2)}%
                      </td>
                    </tr>
                    <tr>
                      <td className="py-2.5 pr-4 font-medium text-[#0F172A]">
                        Behavioral without attention (ablation)
                      </td>
                      <td className="py-2.5 pr-4 text-[#475569]">
                        {metrics.behavioral_no_attention.test_size}
                      </td>
                      <td className="py-2.5 pr-4 tabular-nums text-[#0F172A]">
                        {(metrics.behavioral_no_attention.accuracy * 100).toFixed(2)}%
                      </td>
                      <td className="py-2.5 tabular-nums text-[#475569]">
                        ROC-AUC {metrics.behavioral_no_attention.roc_auc.toFixed(4)}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            )}

            <div className="flex items-start gap-2 rounded-md bg-[#F8FAFC] p-3 text-xs text-[#64748B]">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-[#0F766E]" aria-hidden="true" />
              <p>
                Source: reference notebook cells 366, 384, 398, 401–402. Saved
                historical notebook outputs only, not independently reproduced or
                clinically validated.
              </p>
            </div>
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
