import { useEffect, useState } from "react";
import { Pause, Play } from "lucide-react";
import syntheticFacialUrl from "../../assets/synthetic-facial-sample.svg";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";

const TOTAL_FRAMES = 16;

function PoseFrameIllustration({ frameIndex }) {
  // Deterministic 16-frame synthetic stick-figure arm/head sway (illustrative schematic)
  const phase = (frameIndex / TOTAL_FRAMES) * Math.PI * 2;
  const sway = Math.sin(phase) * 14;
  const leftArmY = 82 - Math.cos(phase) * 18;
  const rightArmY = 82 + Math.cos(phase) * 18;

  return (
    <svg
      viewBox="0 0 240 160"
      className="h-44 w-full rounded-md border border-[#CBD5E1] bg-white"
      role="img"
      aria-label={`Synthetic 16-frame pose schematic, frame ${frameIndex + 1} of ${TOTAL_FRAMES}`}
    >
      <rect width="240" height="160" fill="#F8FAFC" />
      {/* Reference grid */}
      <line x1="20" y1="138" x2="220" y2="138" stroke="#E2E8F0" strokeWidth="2" />
      {/* Synthetic pose skeleton */}
      <circle cx={120 + sway * 0.4} cy="40" r="13" fill="#EEF2FF" stroke="#6366F1" strokeWidth="3" />
      <line x1={120 + sway * 0.3} y1="53" x2={120 + sway * 0.1} y2="100" stroke="#0F766E" strokeWidth="4" strokeLinecap="round" />
      <line x1={120 + sway * 0.25} y1="68" x2={82 + sway * 0.5} y2={leftArmY} stroke="#6366F1" strokeWidth="3.5" strokeLinecap="round" />
      <line x1={120 + sway * 0.25} y1="68" x2={158 + sway * 0.5} y2={rightArmY} stroke="#6366F1" strokeWidth="3.5" strokeLinecap="round" />
      <line x1={120 + sway * 0.1} y1="100" x2={102} y2="136" stroke="#0F766E" strokeWidth="3.5" strokeLinecap="round" />
      <line x1={120 + sway * 0.1} y1="100" x2={138} y2="136" stroke="#0F766E" strokeWidth="3.5" strokeLinecap="round" />
      {/* Keypoint markers */}
      <circle cx={82 + sway * 0.5} cy={leftArmY} r="4" fill="#0F766E" />
      <circle cx={158 + sway * 0.5} cy={rightArmY} r="4" fill="#0F766E" />
      <text x="12" y="20" fontFamily="system-ui, sans-serif" fontSize="10" fontWeight="600" fill="#475569">
        Frame {frameIndex + 1} / {TOTAL_FRAMES} (Synthetic Pose Schematic)
      </text>
    </svg>
  );
}

export function SyntheticSamplePreview({ kind }) {
  const [frameIndex, setFrameIndex] = useState(0);
  const [playing, setPlaying] = useState(true);

  useEffect(() => {
    if (kind !== "behavioral" || !playing) return undefined;
    const timer = setInterval(() => {
      setFrameIndex((prev) => (prev + 1) % TOTAL_FRAMES);
    }, 280);
    return () => clearInterval(timer);
  }, [kind, playing]);

  if (kind === "facial") {
    return (
      <div className="space-y-3 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-sm font-medium text-[#0F172A]">
            Built-in Synthetic Facial Sample
          </span>
          <Badge variant="default">Synthetic Demonstration Asset</Badge>
        </div>
        <div className="flex justify-center">
          <img
            src={syntheticFacialUrl}
            alt="Synthetic geometric facial illustration used for hosted demonstration"
            className="h-48 w-48 rounded-lg border border-[#E2E8F0] bg-white object-contain"
          />
        </div>
        <p className="text-xs text-[#64748B]">
          Non-identifying geometric illustration (224 × 224 schematic). Running the
          demonstration returns a fixed simulated example that is not computed
          from this image.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-medium text-[#0F172A]">
          Built-in Synthetic 16-Frame Pose Sequence
        </span>
        <Badge variant="default">Synthetic Demonstration Asset</Badge>
      </div>
      <PoseFrameIllustration frameIndex={frameIndex} />
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Button
          type="button"
          variant="secondary"
          size="sm"
          onClick={() => setPlaying((p) => !p)}
        >
          {playing ? (
            <>
              <Pause className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Pause Sequence</span>
            </>
          ) : (
            <>
              <Play className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Play Sequence</span>
            </>
          )}
        </Button>
        <span className="text-xs text-[#64748B]">
          Illustrative frame {frameIndex + 1} of {TOTAL_FRAMES}
        </span>
      </div>
      <p className="text-xs text-[#64748B]">
        Non-identifying synthetic pose schematic (not a real video or MP4).
        Running the demonstration returns a fixed simulated example that is not
        computed from this sequence.
      </p>
    </div>
  );
}
