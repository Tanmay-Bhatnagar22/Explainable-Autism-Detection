import { Activity, Lock, Play, RefreshCw, RotateCcw } from "lucide-react";
import {
  AnalysisStatePanel,
  BackendAvailabilityIndicator,
} from "../components/common/AnalysisStatePanel";
import { ProbabilityDistributionChart } from "../components/results/ProbabilityDistributionChart";
import { ResultSummaryCard } from "../components/results/ResultSummaryCard";
import { SimulatedResultBanner } from "../components/results/SimulatedResultBanner";
import { TemporalAttentionChart } from "../components/results/TemporalAttentionChart";
import { MediaUpload } from "../components/upload/MediaUpload";
import { SyntheticSamplePreview } from "../components/upload/SyntheticSamplePreview";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/Card";
import { useAnalysisRequest } from "../hooks/useAnalysisRequest";
import { useBackendStatus } from "../hooks/useBackendStatus";
import { useMediaUpload } from "../hooks/useMediaUpload";
import { formatBytes, formatDuration } from "../lib/mediaValidation";
import {
  BEHAVIORAL_CLASS_LABELS,
  predictBehavioral,
  runBehavioralDemo,
} from "../services/apiClient";

export function BehavioralPage() {
  const { status: backendStatus, modelStatus, refresh: refreshStatus } = useBackendStatus();
  const {
    file,
    previewUrl,
    metadata,
    error: uploadError,
    selectFile,
    clearFile,
    handleMetadataLoaded,
    handleMetadataError,
  } = useMediaUpload("video");
  const uploadAnalysis = useAnalysisRequest(predictBehavioral);
  const demoAnalysis = useAnalysisRequest(runBehavioralDemo);

  const uploadsAllowed =
    backendStatus === "online" && modelStatus?.uploads_allowed === true;
  const hostedDemoMode =
    backendStatus === "online" &&
    modelStatus?.uploads_allowed === false &&
    Boolean(modelStatus?.sample_demo_available);
  const analysis = hostedDemoMode ? demoAnalysis : uploadAnalysis;

  const handleFileSelect = (candidate) => {
    uploadAnalysis.reset();
    selectFile(candidate);
  };

  const handleReset = () => {
    uploadAnalysis.reset();
    demoAnalysis.reset();
    clearFile();
  };

  const handleMetadataErrorWithReset = () => {
    uploadAnalysis.reset();
    handleMetadataError();
  };

  const hasValidPreview = Boolean(file && previewUrl && metadata && !uploadError);
  const serviceAvailable =
    backendStatus === "online" && Boolean(modelStatus?.behavioral_available);
  const canSubmit = hostedDemoMode
    ? serviceAvailable && analysis.status !== "loading"
    : uploadsAllowed &&
      hasValidPreview &&
      serviceAvailable &&
      analysis.status !== "loading";

  const panelState =
    analysis.status === "loading"
      ? "loading"
      : analysis.status === "error"
        ? "error"
        : analysis.status === "success" && analysis.result
          ? "success"
          : uploadError
            ? "error"
            : "empty";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1.5">
          <Badge variant="primary">Branch 2 · Behavioural</Badge>
          <h1 className="text-2xl font-bold text-[#0F172A]">
            Behavioural Analysis
          </h1>
          <p className="max-w-2xl text-sm text-[#475569]">
            Upload a synthetic or non-identifying MP4 clip to validate it with
            FastAPI and inspect the simulated TD/ASD output and 16-frame
            illustrative attention weights.
          </p>
        </div>
        <BackendAvailabilityIndicator
          status={backendStatus}
          available={Boolean(modelStatus?.behavioral_available)}
          branchLabel="Behavioural"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader>
            <div className="flex items-center gap-2">
              <Activity className="h-5 w-5 text-[#0F766E]" aria-hidden="true" />
              <CardTitle>
                {hostedDemoMode
                  ? "Synthetic 16-Frame Demonstration Sample"
                  : "Video Input & Local Player"}
              </CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {backendStatus !== "online" && (
              <div
                role="status"
                className="space-y-3 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-4 text-sm text-[#475569]"
              >
                <p className="font-medium text-[#0F172A]">
                  {backendStatus === "checking"
                    ? "Verifying backend demonstration capabilities…"
                    : "Backend capabilities unavailable"}
                </p>
                <p className="text-xs text-[#64748B]">
                  {backendStatus === "checking"
                    ? "Uploads and demonstration actions remain disabled until the backend confirms the active mode."
                    : "Unable to verify backend capabilities. Public uploads are not assumed available."}
                </p>
                {backendStatus === "offline" && (
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => refreshStatus()}
                  >
                    <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Retry Connection</span>
                  </Button>
                )}
              </div>
            )}

            {hostedDemoMode && (
              <div className="space-y-4">
                <div
                  role="note"
                  className="flex items-start gap-2.5 rounded-lg border border-[#BAE6FD] bg-[#F0F9FF] p-3.5 text-xs text-[#0C4A6E]"
                >
                  <Lock className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                  <p>
                    <span className="font-semibold">Public uploads disabled in hosted mode:</span>{" "}
                    For privacy and security, arbitrary video uploads are blocked on
                    hosted deployments. Use the built-in synthetic 16-frame pose
                    sequence below to run the fixed demonstration.
                  </p>
                </div>
                <SyntheticSamplePreview kind="behavioral" />
              </div>
            )}

            {uploadsAllowed && (
              <MediaUpload
                kind="video"
                file={file}
                previewUrl={previewUrl}
                metadata={metadata}
                error={uploadError}
                disabled={analysis.status === "loading"}
                onFileSelect={handleFileSelect}
                onRemove={handleReset}
                onMetadataLoaded={handleMetadataLoaded}
                onMetadataError={handleMetadataErrorWithReset}
              />
            )}

            {uploadsAllowed && hasValidPreview && (
              <dl className="grid grid-cols-3 gap-3 rounded-md border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-xs">
                <div>
                  <dt className="text-[#64748B]">File Size</dt>
                  <dd className="mt-0.5 font-medium text-[#0F172A]">
                    {formatBytes(file.size)}
                  </dd>
                </div>
                <div>
                  <dt className="text-[#64748B]">Duration</dt>
                  <dd className="mt-0.5 font-medium text-[#0F172A]">
                    {formatDuration(metadata.duration)}
                  </dd>
                </div>
                <div>
                  <dt className="text-[#64748B]">Resolution</dt>
                  <dd className="mt-0.5 font-medium text-[#0F172A]">
                    {metadata.width} × {metadata.height}
                  </dd>
                </div>
              </dl>
            )}

            <div className="flex flex-wrap items-center gap-3 border-t border-[#F1F5F9] pt-4">
              <Button
                variant="primary"
                disabled={!canSubmit}
                onClick={() => (hostedDemoMode ? analysis.run() : analysis.run(file))}
              >
                <Play className="h-4 w-4" aria-hidden="true" />
                <span>
                  {analysis.status === "loading"
                    ? hostedDemoMode
                      ? "Running Demonstration…"
                      : "Running Demo Validation…"
                    : hostedDemoMode
                      ? "Run Demonstration"
                      : "Run Behavioural Demo"}
                </span>
              </Button>
              <Button
                variant="secondary"
                disabled={!file && !uploadError && analysis.status === "idle"}
                onClick={handleReset}
              >
                <RotateCcw className="h-4 w-4" aria-hidden="true" />
                <span>Clear / Reset</span>
              </Button>
            </div>
          </CardContent>
        </Card>

        <div className="space-y-4 lg:col-span-5">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <CardTitle>Demonstration Results</CardTitle>
                <Badge variant="warning">Simulated Output</Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <AnalysisStatePanel
                state={panelState}
                errorMessage={analysis.error || uploadError}
                loadingMessage={
                  hostedDemoMode
                    ? "Running behavioural demonstration…"
                    : "Validating media…"
                }
                emptyTitle={
                  hostedDemoMode
                    ? "Ready to run behavioural demonstration"
                    : hasValidPreview
                      ? "Ready to run behavioural demonstration"
                      : "No MP4 video selected"
                }
                emptyDescription={
                  hostedDemoMode
                    ? serviceAvailable
                      ? "Click Run Demonstration to inspect the fixed simulated TD/ASD output and illustrative attention weights."
                      : "Waiting for the hosted behavioural demonstration endpoint."
                    : hasValidPreview
                      ? serviceAvailable
                        ? "Click Run Behavioural Demo to validate the MP4 with FastAPI and view the fixed mock output."
                        : "Waiting for the behavioural backend service to become available."
                      : "Choose a valid MP4 video (max 25 MiB, 30 s, 4096 × 4096) to begin."
                }
              >
                {analysis.result && (
                  <div className="space-y-4">
                    <SimulatedResultBanner
                      mode={analysis.result.mode}
                      message={analysis.result.message}
                    />
                    <ResultSummaryCard
                      branchLabel="Example Output Class"
                      prediction={analysis.result.prediction}
                      modelScore={analysis.result.model_score}
                      subtitle="Simulated class label and example score only — not a medical diagnosis or autism risk percentage."
                    />
                    <ProbabilityDistributionChart
                      title="TD / ASD Example Score Distribution"
                      scores={analysis.result.scores}
                      orderedKeys={BEHAVIORAL_CLASS_LABELS}
                      highlightedKey={analysis.result.prediction}
                    />
                  </div>
                )}
              </AnalysisStatePanel>

              {analysis.status === "error" && canSubmit && (
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => (hostedDemoMode ? analysis.run() : analysis.run(file))}
                >
                  <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Retry Request</span>
                </Button>
              )}
            </CardContent>
          </Card>
        </div>
      </div>

      {analysis.status === "success" && analysis.result && (
        <TemporalAttentionChart weights={analysis.result.explanation.weights} />
      )}
    </div>
  );
}
