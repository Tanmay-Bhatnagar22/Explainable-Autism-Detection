import { AlertTriangle, Lock, Play, RefreshCw, RotateCcw, Smile } from "lucide-react";
import {
  AnalysisStatePanel,
  BackendAvailabilityIndicator,
} from "../components/common/AnalysisStatePanel";
import { ExplanationUnavailableCard } from "../components/results/ExplanationUnavailableCard";
import { ProbabilityDistributionChart } from "../components/results/ProbabilityDistributionChart";
import { ResultSummaryCard } from "../components/results/ResultSummaryCard";
import { SimulatedResultBanner } from "../components/results/SimulatedResultBanner";
import { MediaUpload } from "../components/upload/MediaUpload";
import { SyntheticSamplePreview } from "../components/upload/SyntheticSamplePreview";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/Card";
import { useAnalysisRequest } from "../hooks/useAnalysisRequest";
import { useBackendStatus } from "../hooks/useBackendStatus";
import { useMediaUpload } from "../hooks/useMediaUpload";
import {
  FACIAL_EMOTION_LABELS,
  predictFacial,
  runFacialDemo,
} from "../services/apiClient";

export function FacialPage() {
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
  } = useMediaUpload("image");
  const uploadAnalysis = useAnalysisRequest(predictFacial);
  const demoAnalysis = useAnalysisRequest(runFacialDemo);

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

  const handleMetadataLoadedWithReset = (loaded) => {
    handleMetadataLoaded(loaded);
  };

  const handleMetadataErrorWithReset = () => {
    uploadAnalysis.reset();
    handleMetadataError();
  };

  const hasValidPreview = Boolean(file && previewUrl && metadata && !uploadError);
  const serviceAvailable =
    backendStatus === "online" && Boolean(modelStatus?.facial_available);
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
          <Badge variant="primary">Branch 1 · Facial Emotion</Badge>
          <h1 className="text-2xl font-bold text-[#0F172A]">
            Facial Emotion Analysis
          </h1>
          <p className="max-w-2xl text-sm text-[#475569]">
            Upload a synthetic or non-identifying JPEG/PNG image to validate it
            against the backend and inspect the simulated six-class emotion output.
          </p>
        </div>
        <BackendAvailabilityIndicator
          status={backendStatus}
          available={Boolean(modelStatus?.facial_available)}
          branchLabel="Facial"
        />
      </div>

      <div
        role="note"
        className="flex items-start gap-2.5 rounded-lg border border-[#E2E8F0] bg-white p-4 text-sm text-[#475569]"
      >
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#B45309]" aria-hidden="true" />
        <p>
          <span className="font-semibold text-[#0F172A]">
            Facial emotion classification is not autism detection:
          </span>{" "}
          Output classes (<code className="text-xs">Natural</code>,{" "}
          <code className="text-xs">anger</code>, <code className="text-xs">fear</code>,{" "}
          <code className="text-xs">joy</code>, <code className="text-xs">sadness</code>,{" "}
          <code className="text-xs">surprise</code>) are model categories only and do
          not establish autism status.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader>
            <div className="flex items-center gap-2">
              <Smile className="h-5 w-5 text-[#0F766E]" aria-hidden="true" />
              <CardTitle>
                {hostedDemoMode
                  ? "Synthetic Demonstration Sample"
                  : "Image Input & Local Preview"}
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
                    For privacy and security, arbitrary image uploads are blocked on
                    hosted deployments. Use the built-in synthetic sample below to run
                    the fixed demonstration.
                  </p>
                </div>
                <SyntheticSamplePreview kind="facial" />
              </div>
            )}

            {uploadsAllowed && (
              <MediaUpload
                kind="image"
                file={file}
                previewUrl={previewUrl}
                metadata={metadata}
                error={uploadError}
                disabled={analysis.status === "loading"}
                onFileSelect={handleFileSelect}
                onRemove={handleReset}
                onMetadataLoaded={handleMetadataLoadedWithReset}
                onMetadataError={handleMetadataErrorWithReset}
              />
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
                      : "Run Facial Demo"}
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
                  hostedDemoMode ? "Running facial demonstration…" : "Validating media…"
                }
                emptyTitle={
                  hostedDemoMode
                    ? "Ready to run facial demonstration"
                    : hasValidPreview
                      ? "Ready to run facial demonstration"
                      : "No facial image selected"
                }
                emptyDescription={
                  hostedDemoMode
                    ? serviceAvailable
                      ? "Click Run Demonstration to inspect the fixed simulated six-class emotion output."
                      : "Waiting for the hosted facial demonstration endpoint."
                    : hasValidPreview
                      ? serviceAvailable
                        ? "Click Run Facial Demo to validate the image with FastAPI and view the fixed mock output."
                        : "Waiting for the facial backend service to become available."
                      : "Choose a valid JPEG or PNG image (max 5 MiB, 16 MP) to begin."
                }
              >
                {analysis.result && (
                  <div className="space-y-4">
                    <SimulatedResultBanner
                      mode={analysis.result.mode}
                      message={analysis.result.message}
                    />
                    <ResultSummaryCard
                      branchLabel="Example Predicted Emotion"
                      prediction={analysis.result.prediction}
                      modelScore={analysis.result.model_score}
                      subtitle="Emotion label only — not an autism indicator."
                    />
                    <ProbabilityDistributionChart
                      title="Six-Class Emotion Score Distribution"
                      scores={analysis.result.scores}
                      orderedKeys={FACIAL_EMOTION_LABELS}
                      highlightedKey={analysis.result.prediction}
                    />
                    <ExplanationUnavailableCard
                      reason={analysis.result.explanation?.reason}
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

              {analysis.status !== "success" && (
                <ExplanationUnavailableCard reason="Grad-CAM is not available in demo mode." />
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
