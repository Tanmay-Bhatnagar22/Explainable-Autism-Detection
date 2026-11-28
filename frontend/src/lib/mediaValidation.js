export const MAX_IMAGE_BYTES = 5 * 1024 * 1024; // 5 MiB
export const MAX_IMAGE_PIXELS = 16_000_000; // 16 megapixels

export const MAX_VIDEO_BYTES = 25 * 1024 * 1024; // 25 MiB
export const MAX_VIDEO_DURATION_SECONDS = 30;
export const MAX_VIDEO_DIMENSION = 4096;
export const MAX_VIDEO_PIXELS = 16_000_000; // 16 megapixels

const IMAGE_EXTENSIONS = new Set([".jpg", ".jpeg", ".png"]);
const IMAGE_MIMES = new Set(["image/jpeg", "image/jpg", "image/png"]);

const VIDEO_EXTENSIONS = new Set([".mp4"]);
const VIDEO_MIMES = new Set(["video/mp4"]);

function getExtension(filename = "") {
  const idx = filename.lastIndexOf(".");
  return idx >= 0 ? filename.slice(idx).toLowerCase() : "";
}

export function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes < 0) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KiB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MiB`;
}

export function formatDuration(seconds) {
  if (!Number.isFinite(seconds) || seconds <= 0) return "0.0 s";
  return `${seconds.toFixed(1)} s`;
}

export function validateImageFile(file) {
  if (!file) {
    return { ok: false, error: "Please choose a JPEG or PNG image." };
  }
  if (file.size <= 0) {
    return { ok: false, error: "The selected image file is empty." };
  }
  const ext = getExtension(file.name);
  if (!IMAGE_EXTENSIONS.has(ext)) {
    return { ok: false, error: "Unsupported file extension. Choose a .jpg, .jpeg, or .png image." };
  }
  const mime = (file.type || "").toLowerCase();
  if (mime && !IMAGE_MIMES.has(mime)) {
    return { ok: false, error: "Unsupported MIME type. Choose a JPEG or PNG image." };
  }
  if (file.size > MAX_IMAGE_BYTES) {
    return {
      ok: false,
      error: `Image exceeds the 5 MiB limit (${formatBytes(file.size)} selected).`,
    };
  }
  return { ok: true, error: null };
}

export function validateImageDimensions(width, height) {
  if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) {
    return { ok: false, error: "Unable to verify image dimensions." };
  }
  if (width * height > MAX_IMAGE_PIXELS) {
    return {
      ok: false,
      error: `Image resolution (${width} × ${height}) exceeds the 16 million pixel limit.`,
    };
  }
  return { ok: true, error: null };
}

export function validateVideoFile(file) {
  if (!file) {
    return { ok: false, error: "Please choose an MP4 video." };
  }
  if (file.size <= 0) {
    return { ok: false, error: "The selected video file is empty." };
  }
  const ext = getExtension(file.name);
  if (!VIDEO_EXTENSIONS.has(ext)) {
    return { ok: false, error: "Unsupported file extension. Choose an .mp4 video." };
  }
  const mime = (file.type || "").toLowerCase();
  if (mime && !VIDEO_MIMES.has(mime)) {
    return { ok: false, error: "Unsupported MIME type. Choose an MP4 video." };
  }
  if (file.size > MAX_VIDEO_BYTES) {
    return {
      ok: false,
      error: `Video exceeds the 25 MiB limit (${formatBytes(file.size)} selected).`,
    };
  }
  return { ok: true, error: null };
}

export function validateVideoMetadata({ duration, width, height }) {
  if (!Number.isFinite(duration) || duration <= 0) {
    return { ok: false, error: "Video duration could not be verified." };
  }
  if (duration > MAX_VIDEO_DURATION_SECONDS) {
    return {
      ok: false,
      error: `Video duration (${formatDuration(duration)}) exceeds the 30 second limit.`,
    };
  }
  if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) {
    return { ok: false, error: "Video dimensions could not be verified." };
  }
  if (
    width > MAX_VIDEO_DIMENSION ||
    height > MAX_VIDEO_DIMENSION ||
    width * height > MAX_VIDEO_PIXELS
  ) {
    return {
      ok: false,
      error: `Video resolution (${width} × ${height}) exceeds the 4096 × 4096 / 16 million pixel limit.`,
    };
  }
  return { ok: true, error: null };
}
