const DEFAULT_TIMEOUT_MS = 10_000;
const UPLOAD_TIMEOUT_MS = 30_000;
const SCORE_SUM_TOLERANCE = 1e-4;

export const FACIAL_EMOTION_LABELS = [
  "Natural",
  "anger",
  "fear",
  "joy",
  "sadness",
  "surprise",
];

export const BEHAVIORAL_CLASS_LABELS = ["TD", "ASD"];

export class ApiClientError extends Error {
  constructor(
    message,
    { status = 0, code = "NETWORK_ERROR", isNetworkError = false } = {}
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.isNetworkError = isNetworkError;
  }
}

function isFiniteUnit(value) {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 1;
}

function validateScoreMap(scores, expectedLabels, prediction, modelScore, branchLabel) {
  if (!scores || typeof scores !== "object" || Array.isArray(scores)) {
    throw new ApiClientError(`Invalid ${branchLabel} scores payload.`, {
      code: "INVALID_RESPONSE",
    });
  }
  const actualKeys = Object.keys(scores);
  if (
    actualKeys.length !== expectedLabels.length ||
    !expectedLabels.every((label) => Object.prototype.hasOwnProperty.call(scores, label))
  ) {
    throw new ApiClientError(`Unexpected ${branchLabel} class keys in response.`, {
      code: "INVALID_RESPONSE",
    });
  }
  let sum = 0;
  let maxScore = -1;
  for (const label of expectedLabels) {
    const val = scores[label];
    if (!isFiniteUnit(val)) {
      throw new ApiClientError(`Invalid score value for ${label}.`, {
        code: "INVALID_RESPONSE",
      });
    }
    if (val > maxScore) {
      maxScore = val;
    }
    sum += val;
  }
  if (Math.abs(sum - 1) > SCORE_SUM_TOLERANCE) {
    throw new ApiClientError(`${branchLabel} scores do not sum to 1.`, {
      code: "INVALID_RESPONSE",
    });
  }
  const predictedScore = scores[prediction];
  if (
    Math.abs(predictedScore - maxScore) > SCORE_SUM_TOLERANCE ||
    Math.abs(predictedScore - modelScore) > SCORE_SUM_TOLERANCE
  ) {
    throw new ApiClientError(
      `Inconsistent ${branchLabel} prediction and model_score values.`,
      { code: "INVALID_RESPONSE" }
    );
  }
}

export function validateFacialResponse(data) {
  if (!data || typeof data !== "object") {
    throw new ApiClientError("Malformed facial response.", { code: "INVALID_RESPONSE" });
  }
  if (data.mode !== "mock" || data.is_simulated !== true) {
    throw new ApiClientError(
      "Rejected non-simulated or live facial response in Demo Mode.",
      { code: "UNSUPPORTED_MODE" }
    );
  }
  if (data.branch !== "facial" || typeof data.message !== "string" || !data.message) {
    throw new ApiClientError("Invalid facial response metadata.", {
      code: "INVALID_RESPONSE",
    });
  }
  if (!FACIAL_EMOTION_LABELS.includes(data.prediction) || !isFiniteUnit(data.model_score)) {
    throw new ApiClientError("Invalid facial prediction fields.", {
      code: "INVALID_RESPONSE",
    });
  }
  validateScoreMap(
    data.scores,
    FACIAL_EMOTION_LABELS,
    data.prediction,
    data.model_score,
    "facial"
  );
  if (
    data.explanation?.kind !== "unavailable" ||
    typeof data.explanation?.reason !== "string" ||
    !data.explanation.reason
  ) {
    throw new ApiClientError("Invalid facial explanation metadata.", {
      code: "INVALID_RESPONSE",
    });
  }
  return data;
}

export function validateBehavioralResponse(data) {
  if (!data || typeof data !== "object") {
    throw new ApiClientError("Malformed behavioral response.", { code: "INVALID_RESPONSE" });
  }
  if (data.mode !== "mock" || data.is_simulated !== true) {
    throw new ApiClientError(
      "Rejected non-simulated or live behavioral response in Demo Mode.",
      { code: "UNSUPPORTED_MODE" }
    );
  }
  if (data.branch !== "behavioral" || typeof data.message !== "string" || !data.message) {
    throw new ApiClientError("Invalid behavioral response metadata.", {
      code: "INVALID_RESPONSE",
    });
  }
  if (!BEHAVIORAL_CLASS_LABELS.includes(data.prediction) || !isFiniteUnit(data.model_score)) {
    throw new ApiClientError("Invalid behavioral prediction fields.", {
      code: "INVALID_RESPONSE",
    });
  }
  validateScoreMap(
    data.scores,
    BEHAVIORAL_CLASS_LABELS,
    data.prediction,
    data.model_score,
    "behavioral"
  );
  const weights = data.explanation?.weights;
  if (
    data.explanation?.kind !== "illustrative_attention" ||
    !Array.isArray(weights) ||
    weights.length !== 16 ||
    !weights.every(isFiniteUnit)
  ) {
    throw new ApiClientError("Invalid illustrative attention payload.", {
      code: "INVALID_RESPONSE",
    });
  }
  const weightSum = weights.reduce((acc, w) => acc + w, 0);
  if (Math.abs(weightSum - 1) > SCORE_SUM_TOLERANCE) {
    throw new ApiClientError("Attention weights do not sum to 1.", {
      code: "INVALID_RESPONSE",
    });
  }
  return data;
}

export function validateModelStatusResponse(data) {
  if (!data || typeof data !== "object") {
    throw new ApiClientError("Malformed backend capability response.", {
      code: "INVALID_RESPONSE",
    });
  }
  if (data.mode !== "mock") {
    throw new ApiClientError("Unsupported backend mode in capability response.", {
      code: "UNSUPPORTED_MODE",
    });
  }
  const requiredBooleans = [
    "live_available",
    "facial_available",
    "behavioral_available",
    "gradcam_available",
    "uploads_allowed",
    "sample_demo_available",
  ];
  for (const field of requiredBooleans) {
    if (typeof data[field] !== "boolean") {
      throw new ApiClientError(`Invalid capability flag '${field}'.`, {
        code: "INVALID_RESPONSE",
      });
    }
  }
  if (data.attention_kind !== "illustrative") {
    throw new ApiClientError("Unexpected attention_kind in capability response.", {
      code: "INVALID_RESPONSE",
    });
  }
  return data;
}

export function validateMetricsResponse(data) {
  if (!data || typeof data !== "object") {
    throw new ApiClientError("Malformed metrics response.", { code: "INVALID_RESPONSE" });
  }
  if (
    data.source !== "notebook_saved_outputs" ||
    data.independently_verified !== false
  ) {
    throw new ApiClientError("Unexpected metrics provenance metadata.", {
      code: "INVALID_RESPONSE",
    });
  }
  const { facial, behavioral, behavioral_no_attention: ablation } = data;
  const validFacial =
    facial &&
    Number.isInteger(facial.test_size) &&
    facial.test_size > 0 &&
    isFiniteUnit(facial.accuracy) &&
    isFiniteUnit(facial.macro_f1);
  const validBehavioral =
    behavioral &&
    Number.isInteger(behavioral.test_size) &&
    behavioral.test_size > 0 &&
    isFiniteUnit(behavioral.accuracy) &&
    isFiniteUnit(behavioral.roc_auc) &&
    isFiniteUnit(behavioral.asd_recall);
  const validAblation =
    ablation &&
    Number.isInteger(ablation.test_size) &&
    ablation.test_size > 0 &&
    isFiniteUnit(ablation.accuracy) &&
    isFiniteUnit(ablation.roc_auc);

  if (!validFacial || !validBehavioral || !validAblation) {
    throw new ApiClientError("Invalid metrics values returned by backend.", {
      code: "INVALID_RESPONSE",
    });
  }
  return data;
}

/**
 * Perform a Fetch API request against relative `/api` endpoints with sanitized error handling.
 */
export async function apiRequest(
  path,
  { method = "GET", body, headers, signal, timeoutMs = DEFAULT_TIMEOUT_MS } = {}
) {
  const controller = new AbortController();
  const timeoutId = setTimeout(
    () => controller.abort(new DOMException("Request timed out", "TimeoutError")),
    timeoutMs
  );

  const onExternalAbort = () => controller.abort(signal?.reason);
  if (signal) {
    if (signal.aborted) {
      clearTimeout(timeoutId);
      throw new ApiClientError("Request was cancelled.", {
        code: "ABORTED",
        isNetworkError: true,
      });
    }
    signal.addEventListener("abort", onExternalAbort, { once: true });
  }

  try {
    const response = await fetch(path, {
      method,
      body,
      headers: {
        Accept: "application/json",
        ...headers,
      },
      signal: controller.signal,
    });

    const contentType = response.headers.get("content-type") || "";
    const isJson = contentType.includes("application/json");
    const payload = isJson ? await response.json().catch(() => null) : null;

    if (!response.ok) {
      const apiCode = payload?.error?.code || "HTTP_ERROR";
      const apiMessage =
        payload?.error?.message ||
        `Backend request failed with status ${response.status}.`;
      throw new ApiClientError(apiMessage, {
        status: response.status,
        code: apiCode,
        isNetworkError: false,
      });
    }

    if (payload === null) {
      throw new ApiClientError("Unexpected non-JSON response from backend.", {
        status: response.status,
        code: "INVALID_RESPONSE",
        isNetworkError: false,
      });
    }

    return payload;
  } catch (error) {
    if (error instanceof ApiClientError) {
      throw error;
    }
    if (error?.name === "TimeoutError" || controller.signal.reason?.name === "TimeoutError") {
      throw new ApiClientError("Backend request timed out. Please try again.", {
        code: "TIMEOUT",
        isNetworkError: true,
      });
    }
    if (error?.name === "AbortError") {
      throw new ApiClientError("Request was cancelled.", {
        code: "ABORTED",
        isNetworkError: true,
      });
    }
    throw new ApiClientError(
      "Unable to reach the backend service. Please verify the API server is running and try again.",
      {
        code: "BACKEND_UNAVAILABLE",
        isNetworkError: true,
      }
    );
  } finally {
    clearTimeout(timeoutId);
    if (signal) {
      signal.removeEventListener("abort", onExternalAbort);
    }
  }
}

export async function fetchHealth(options = {}) {
  return apiRequest("/api/health", { method: "GET", ...options });
}

export async function fetchModelStatus(options = {}) {
  const data = await apiRequest("/api/models/status", { method: "GET", ...options });
  return validateModelStatusResponse(data);
}

export async function runFacialDemo(options = {}) {
  const data = await apiRequest("/api/demo/facial", {
    method: "POST",
    ...options,
  });
  return validateFacialResponse(data);
}

export async function runBehavioralDemo(options = {}) {
  const data = await apiRequest("/api/demo/behavioral", {
    method: "POST",
    ...options,
  });
  return validateBehavioralResponse(data);
}

export async function fetchMetrics(options = {}) {
  const data = await apiRequest("/api/metrics", { method: "GET", ...options });
  return validateMetricsResponse(data);
}

export async function predictFacial(file, options = {}) {
  const formData = new FormData();
  formData.append("file", file);
  const data = await apiRequest("/api/predict/facial", {
    method: "POST",
    body: formData,
    timeoutMs: UPLOAD_TIMEOUT_MS,
    ...options,
  });
  return validateFacialResponse(data);
}

export async function predictBehavioral(file, options = {}) {
  const formData = new FormData();
  formData.append("file", file);
  const data = await apiRequest("/api/predict/behavioral", {
    method: "POST",
    body: formData,
    timeoutMs: UPLOAD_TIMEOUT_MS,
    ...options,
  });
  return validateBehavioralResponse(data);
}
