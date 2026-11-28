import { useId, useRef, useState } from "react";
import { AlertCircle, Film, ImageIcon, RefreshCw, Trash2, UploadCloud } from "lucide-react";
import { formatBytes, formatDuration } from "../../lib/mediaValidation";
import { Button } from "../ui/Button";

export function MediaUpload({
  kind,
  file,
  previewUrl,
  metadata,
  error,
  disabled = false,
  onFileSelect,
  onRemove,
  onMetadataLoaded,
  onMetadataError,
}) {
  const inputRef = useRef(null);
  const inputId = useId();
  const helpId = useId();
  const [isDragging, setIsDragging] = useState(false);

  const isImage = kind === "image";
  const accept = isImage ? ".jpg,.jpeg,.png,image/jpeg,image/png" : ".mp4,video/mp4";

  const openPicker = () => {
    if (!disabled) {
      inputRef.current?.click();
    }
  };

  const handleInputChange = (event) => {
    const selected = event.target.files?.[0];
    event.target.value = "";
    if (selected) {
      onFileSelect(selected);
    }
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setIsDragging(false);
    if (disabled) return;
    const dropped = event.dataTransfer?.files?.[0];
    if (dropped) {
      onFileSelect(dropped);
    }
  };

  const handleKeyDown = (event) => {
    if (disabled) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openPicker();
    }
  };

  return (
    <div className="space-y-4">
      <input
        ref={inputRef}
        id={inputId}
        type="file"
        accept={accept}
        disabled={disabled}
        onChange={handleInputChange}
        className="sr-only"
        aria-describedby={helpId}
      />

      {!file && (
        <div
          role="button"
          tabIndex={disabled ? -1 : 0}
          aria-disabled={disabled}
          aria-label={isImage ? "Upload JPEG or PNG image" : "Upload MP4 video"}
          onClick={openPicker}
          onKeyDown={handleKeyDown}
          onDragOver={(event) => {
            event.preventDefault();
            if (!disabled) setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          className={[
            "flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 text-center transition-colors",
            disabled
              ? "cursor-not-allowed border-[#E2E8F0] bg-[#F8FAFC] opacity-60"
              : isDragging
                ? "cursor-pointer border-[#0F766E] bg-[#F0FDFA]"
                : "cursor-pointer border-[#CBD5E1] bg-[#F8FAFC] hover:border-[#0F766E] hover:bg-[#F0FDFA]/50",
          ].join(" ")}
        >
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-white text-[#0F766E] shadow-xs border border-[#E2E8F0]">
            <UploadCloud className="h-6 w-6" aria-hidden="true" />
          </div>
          <p className="text-sm font-medium text-[#0F172A]">
            Drag and drop {isImage ? "a JPEG or PNG image" : "an MP4 video"} here, or{" "}
            <span className="text-[#0F766E] underline underline-offset-2">
              browse files
            </span>
          </p>
          <p id={helpId} className="mt-1.5 text-xs text-[#64748B]">
            {isImage
              ? "JPEG or PNG · Max 5 MiB · Max 16 million pixels"
              : "MP4 only · Max 25 MiB · Max 30 seconds · Max 4096 × 4096 (16 MP)"}
          </p>
        </div>
      )}

      {file && previewUrl && (
        <div className="overflow-hidden rounded-lg border border-[#E2E8F0] bg-white">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#F1F5F9] bg-[#F8FAFC] px-4 py-3">
            <div className="flex min-w-0 items-center gap-2.5">
              {isImage ? (
                <ImageIcon className="h-4 w-4 shrink-0 text-[#0F766E]" aria-hidden="true" />
              ) : (
                <Film className="h-4 w-4 shrink-0 text-[#0F766E]" aria-hidden="true" />
              )}
              <div className="min-w-0">
                <p className="truncate text-sm font-medium text-[#0F172A]" title={file.name}>
                  {file.name}
                </p>
                <p className="text-xs text-[#64748B]">
                  {formatBytes(file.size)}
                  {metadata?.width && metadata?.height
                    ? ` · ${metadata.width} × ${metadata.height} px`
                    : ""}
                  {metadata?.duration ? ` · ${formatDuration(metadata.duration)}` : ""}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="secondary"
                size="sm"
                disabled={disabled}
                onClick={openPicker}
              >
                <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Replace</span>
              </Button>
              <Button
                variant="ghost"
                size="sm"
                disabled={disabled}
                onClick={onRemove}
                aria-label="Remove selected file"
              >
                <Trash2 className="h-3.5 w-3.5 text-[#DC2626]" aria-hidden="true" />
                <span className="text-[#DC2626]">Remove</span>
              </Button>
            </div>
          </div>

          <div className="flex items-center justify-center bg-[#0F172A]/5 p-4">
            {isImage ? (
              <img
                src={previewUrl}
                alt={`Local preview of ${file.name}`}
                className="max-h-80 w-auto rounded border border-[#E2E8F0] bg-white object-contain"
                onLoad={(event) => {
                  const img = event.currentTarget;
                  onMetadataLoaded({
                    width: img.naturalWidth,
                    height: img.naturalHeight,
                  });
                }}
                onError={onMetadataError}
              />
            ) : (
              <video
                src={previewUrl}
                controls
                preload="metadata"
                className="max-h-80 w-full max-w-xl rounded border border-[#E2E8F0] bg-black"
                onLoadedMetadata={(event) => {
                  const vid = event.currentTarget;
                  onMetadataLoaded({
                    duration: vid.duration,
                    width: vid.videoWidth,
                    height: vid.videoHeight,
                  });
                }}
                onError={onMetadataError}
              />
            )}
          </div>
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-md border border-[#FECACA] bg-[#FEF2F2] p-3 text-sm text-[#991B1B]"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      <p className="text-xs text-[#64748B]">
        Local previews stay in browser memory only and are never saved. Client-side
        checks improve usability and do not replace authoritative backend validation.
      </p>
    </div>
  );
}
