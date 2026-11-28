import {
  Activity,
  AlertCircle,
  BarChart3,
  Loader2,
  RefreshCw,
  ShieldAlert,
  Smile,
} from "lucide-react";
import { AblationComparisonChart } from "../components/results/AblationComparisonChart";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/Card";
import { useResearchMetrics } from "../hooks/useResearchMetrics";

export function ResearchPage() {
  const { status, metrics, error, retry } = useResearchMetrics();

  const accuracyImprovementPct = metrics
    ? ((metrics.behavioral.accuracy - metrics.behavioral_no_attention.accuracy) * 100).toFixed(2)
    : null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1.5">
          <Badge variant="accent">Saved Notebook Outputs · /api/metrics</Badge>
          <h1 className="text-2xl font-bold text-[#0F172A]">
            Research &amp; Performance
          </h1>
          <p className="max-w-3xl text-sm text-[#475569]">
            Historical evaluation metrics loaded from{" "}
            <code className="rounded bg-[#F1F5F9] px-1.5 py-0.5 text-xs">
              GET /api/metrics
            </code>
            . These saved notebook results are distinct from Demo Mode simulated
            predictions.
          </p>
        </div>
        {metrics && (
          <div className="flex flex-wrap gap-2">
            <Badge variant="default">source: {metrics.source}</Badge>
            <Badge variant="warning">
              independently_verified: {String(metrics.independently_verified)}
            </Badge>
          </div>
        )}
      </div>

      {status === "loading" && (
        <Card>
          <CardContent className="flex items-center justify-center gap-2 py-12 text-sm text-[#475569]">
            <Loader2 className="h-5 w-5 animate-spin text-[#0F766E]" aria-hidden="true" />
            <span>Loading saved notebook metrics from backend…</span>
          </CardContent>
        </Card>
      )}

      {status === "error" && (
        <Card className="border-[#FECACA] bg-[#FEF2F2]">
          <CardContent className="flex flex-wrap items-center justify-between gap-4 p-5 text-sm text-[#991B1B]">
            <div className="flex items-start gap-2.5">
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
              <div>
                <p className="font-semibold">Unable to load research metrics</p>
                <p className="mt-0.5 text-xs">{error}</p>
              </div>
            </div>
            <Button variant="secondary" size="sm" onClick={retry}>
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Retry</span>
            </Button>
          </CardContent>
        </Card>
      )}

      {status === "success" && metrics && (
        <>
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Smile className="h-5 w-5 text-[#0F766E]" aria-hidden="true" />
                    <CardTitle>Facial Emotion Branch</CardTitle>
                  </div>
                  <Badge variant="default">n = {metrics.facial.test_size}</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-[#475569]">
                <p>
                  <span className="font-medium text-[#0F172A]">Architecture:</span>{" "}
                  EfficientNet-B0 (1280 → 512-dim embedding, RGB 224×224)
                </p>
                <p>
                  <span className="font-medium text-[#0F172A]">Classes:</span>{" "}
                  Natural, anger, fear, joy, sadness, surprise
                </p>
                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div className="rounded-md border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <p className="text-xs text-[#64748B]">Accuracy</p>
                    <p className="mt-0.5 text-lg font-bold tabular-nums text-[#0F172A]">
                      {(metrics.facial.accuracy * 100).toFixed(2)}%
                    </p>
                  </div>
                  <div className="rounded-md border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <p className="text-xs text-[#64748B]">Macro F1</p>
                    <p className="mt-0.5 text-lg font-bold tabular-nums text-[#0F172A]">
                      {metrics.facial.macro_f1.toFixed(4)}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Activity className="h-5 w-5 text-[#6366F1]" aria-hidden="true" />
                    <CardTitle>Behavioural Branch (With Attention)</CardTitle>
                  </div>
                  <Badge variant="default">n = {metrics.behavioral.test_size}</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-[#475569]">
                <p>
                  <span className="font-medium text-[#0F172A]">Architecture:</span>{" "}
                  MobileNetV3-Small (576) + 2-layer BiLSTM (128) + temporal softmax attention
                </p>
                <p>
                  <span className="font-medium text-[#0F172A]">Classes:</span>{" "}
                  0 = TD, 1 = ASD (16 sampled frames)
                </p>
                <div className="grid grid-cols-3 gap-3 pt-1">
                  <div className="rounded-md border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <p className="text-xs text-[#64748B]">Accuracy</p>
                    <p className="mt-0.5 text-lg font-bold tabular-nums text-[#0F172A]">
                      {(metrics.behavioral.accuracy * 100).toFixed(2)}%
                    </p>
                  </div>
                  <div className="rounded-md border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <p className="text-xs text-[#64748B]">ROC-AUC</p>
                    <p className="mt-0.5 text-lg font-bold tabular-nums text-[#0F172A]">
                      {metrics.behavioral.roc_auc.toFixed(4)}
                    </p>
                  </div>
                  <div className="rounded-md border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                    <p className="text-xs text-[#64748B]">ASD Recall</p>
                    <p className="mt-0.5 text-lg font-bold tabular-nums text-[#0F172A]">
                      {(metrics.behavioral.asd_recall * 100).toFixed(2)}%
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <BarChart3 className="h-5 w-5 text-[#0F766E]" aria-hidden="true" />
                  <CardTitle>Attention vs. No-Attention Ablation Comparison</CardTitle>
                </div>
                <Badge variant="primary">
                  +{accuracyImprovementPct} percentage points accuracy
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-6">
              <AblationComparisonChart
                behavioral={metrics.behavioral}
                ablation={metrics.behavioral_no_attention}
              />

              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#E2E8F0] text-xs uppercase text-[#64748B]">
                      <th className="py-2 pr-4 font-medium">Variant</th>
                      <th className="py-2 pr-4 font-medium">Test Size</th>
                      <th className="py-2 pr-4 font-medium">Accuracy</th>
                      <th className="py-2 font-medium">ROC-AUC</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F1F5F9]">
                    <tr>
                      <td className="py-2.5 pr-4 font-medium text-[#0F172A]">
                        Behavioural with temporal attention
                      </td>
                      <td className="py-2.5 pr-4 text-[#475569]">
                        {metrics.behavioral.test_size}
                      </td>
                      <td className="py-2.5 pr-4 font-semibold tabular-nums text-[#0F766E]">
                        {(metrics.behavioral.accuracy * 100).toFixed(2)}%
                      </td>
                      <td className="py-2.5 font-semibold tabular-nums text-[#0F766E]">
                        {metrics.behavioral.roc_auc.toFixed(4)}
                      </td>
                    </tr>
                    <tr>
                      <td className="py-2.5 pr-4 font-medium text-[#0F172A]">
                        Behavioural without attention
                      </td>
                      <td className="py-2.5 pr-4 text-[#475569]">
                        {metrics.behavioral_no_attention.test_size}
                      </td>
                      <td className="py-2.5 pr-4 tabular-nums text-[#475569]">
                        {(metrics.behavioral_no_attention.accuracy * 100).toFixed(2)}%
                      </td>
                      <td className="py-2.5 tabular-nums text-[#475569]">
                        {metrics.behavioral_no_attention.roc_auc.toFixed(4)}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </>
      )}

      <Card className="border-[#E2E8F0] bg-[#F8FAFC]">
        <CardContent className="flex items-start gap-3 p-5 text-sm text-[#475569]">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[#0F766E]" aria-hidden="true" />
          <div className="space-y-1">
            <p className="font-semibold text-[#0F172A]">Documented Limitations</p>
            <ul className="list-disc space-y-1 pl-4 text-xs sm:text-sm">
              <li>Saved notebook outputs only; not independently reproduced or clinically validated.</li>
              <li>Behavioural evaluation used anonymized OpenPose_ADOS data; raw-video compatibility and external generalization are unverified.</li>
              <li>Facial emotion labels are not autism indicators; Grad-CAM heatmap inference is unavailable.</li>
              <li>No validated multimodal fusion score is computed across branches.</li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
