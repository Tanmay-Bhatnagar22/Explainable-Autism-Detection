import assert from "node:assert/strict";
import test from "node:test";

import {
  ApiClientError,
  apiRequest,
  fetchModelStatus,
  predictBehavioral,
  predictFacial,
  runBehavioralDemo,
  runFacialDemo,
  validateBehavioralResponse,
  validateFacialResponse,
  validateMetricsResponse,
  validateModelStatusResponse,
} from "../src/services/apiClient.js";
import {
  validateImageDimensions,
  validateImageFile,
  validateVideoFile,
  validateVideoMetadata,
} from "../src/lib/mediaValidation.js";

function validFacialPayload() {
  return {
    mode: "mock",
    is_simulated: true,
    branch: "facial",
    message: "Fixed example; not derived from uploaded media.",
    prediction: "joy",
    scores: {
      Natural: 0.12,
      anger: 0.02,
      fear: 0.03,
      joy: 0.72,
      sadness: 0.04,
      surprise: 0.07,
    },
    model_score: 0.72,
    explanation: {
      kind: "unavailable",
      reason: "Grad-CAM is not available in demo mode",
    },
  };
}

function validBehavioralPayload() {
  return {
    mode: "mock",
    is_simulated: true,
    branch: "behavioral",
    message: "Fixed example; not derived from uploaded media.",
    prediction: "TD",
    scores: { TD: 0.6, ASD: 0.4 },
    model_score: 0.6,
    explanation: {
      kind: "illustrative_attention",
      weights: [
        0.04, 0.04, 0.05, 0.05, 0.06, 0.07, 0.08, 0.1, 0.09, 0.08, 0.07, 0.06,
        0.06, 0.05, 0.05, 0.05,
      ],
    },
  };
}

function validMetricsPayload() {
  return {
    source: "notebook_saved_outputs",
    independently_verified: false,
    facial: { test_size: 900, accuracy: 0.41333333333333333, macro_f1: 0.2689 },
    behavioral: {
      test_size: 200,
      accuracy: 0.64,
      roc_auc: 0.7435,
      asd_recall: 0.4519,
    },
    behavioral_no_attention: {
      test_size: 200,
      accuracy: 0.54,
      roc_auc: 0.6613,
    },
  };
}

test("facial response contract validation rejects invalid payloads", () => {
  assert.equal(validateFacialResponse(validFacialPayload()).prediction, "joy");

  // Unexpected mode / non-simulated
  assert.throws(() =>
    validateFacialResponse({ ...validFacialPayload(), mode: "live", is_simulated: false })
  );
  assert.throws(() =>
    validateFacialResponse({ ...validFacialPayload(), is_simulated: false })
  );

  // Incorrect branch / missing message
  assert.throws(() =>
    validateFacialResponse({ ...validFacialPayload(), branch: "behavioral" })
  );
  assert.throws(() =>
    validateFacialResponse({ ...validFacialPayload(), message: "" })
  );

  // Invalid prediction label & incorrect score keys
  assert.throws(() =>
    validateFacialResponse({ ...validFacialPayload(), prediction: "happy" })
  );
  const badKeys = validFacialPayload();
  delete badKeys.scores.Natural;
  badKeys.scores.neutral = 0.12;
  assert.throws(() => validateFacialResponse(badKeys));

  // Negative, non-finite, out-of-range, and bad sum
  for (const bad of [-0.1, Number.NaN, Number.POSITIVE_INFINITY, 1.2]) {
    const p = validFacialPayload();
    p.scores.Natural = bad;
    assert.throws(() => validateFacialResponse(p));
  }
  const badSum = validFacialPayload();
  badSum.scores.joy = 0.6;
  badSum.model_score = 0.6;
  assert.throws(() => validateFacialResponse(badSum));

  // Inconsistent prediction and model_score
  assert.throws(() =>
    validateFacialResponse({ ...validFacialPayload(), prediction: "anger" })
  );
  assert.throws(() =>
    validateFacialResponse({ ...validFacialPayload(), model_score: 0.5 })
  );

  // Unexpected explanation type
  assert.throws(() =>
    validateFacialResponse({
      ...validFacialPayload(),
      explanation: { kind: "gradcam", heatmap: [] },
    })
  );
});

test("behavioral response contract validation rejects invalid payloads", () => {
  assert.equal(validateBehavioralResponse(validBehavioralPayload()).prediction, "TD");

  assert.throws(() =>
    validateBehavioralResponse({ ...validBehavioralPayload(), mode: "live" })
  );
  assert.throws(() =>
    validateBehavioralResponse({ ...validBehavioralPayload(), prediction: "ASD" })
  );
  assert.throws(() =>
    validateBehavioralResponse({ ...validBehavioralPayload(), model_score: 0.4 })
  );

  // Invalid attention lengths and weights
  assert.throws(() =>
    validateBehavioralResponse({
      ...validBehavioralPayload(),
      explanation: { kind: "illustrative_attention", weights: [0.5, 0.5] },
    })
  );
  const badWeightSum = validBehavioralPayload();
  badWeightSum.explanation.weights[0] = 0.9;
  assert.throws(() => validateBehavioralResponse(badWeightSum));

  assert.throws(() =>
    validateBehavioralResponse({
      ...validBehavioralPayload(),
      explanation: { kind: "unavailable", reason: "none" },
    })
  );
});

test("metrics response contract validation rejects invalid provenance and values", () => {
  assert.equal(validateMetricsResponse(validMetricsPayload()).facial.test_size, 900);
  assert.throws(() =>
    validateMetricsResponse({ ...validMetricsPayload(), independently_verified: true })
  );
  assert.throws(() =>
    validateMetricsResponse({ ...validMetricsPayload(), source: "live_eval" })
  );
  const badMetric = validMetricsPayload();
  badMetric.facial.accuracy = Number.NaN;
  assert.throws(() => validateMetricsResponse(badMetric));
});

test("apiRequest handles non-JSON, HTTP error envelope, cancellation, and FormData upload", async () => {
  const originalFetch = globalThis.fetch;
  try {
    // Non-JSON response
    globalThis.fetch = async () =>
      new Response("<html>502</html>", {
        status: 502,
        headers: { "content-type": "text/html" },
      });
    await assert.rejects(
      () => apiRequest("/api/health"),
      (err) => err instanceof ApiClientError && err.status === 502
    );

    // Standardized error envelope
    globalThis.fetch = async () =>
      new Response(
        JSON.stringify({
          error: { code: "UNSUPPORTED_MEDIA", message: "Choose a supported file." },
        }),
        { status: 415, headers: { "content-type": "application/json" } }
      );
    await assert.rejects(
      () => apiRequest("/api/predict/facial", { method: "POST" }),
      (err) =>
        err instanceof ApiClientError &&
        err.status === 415 &&
        err.code === "UNSUPPORTED_MEDIA"
    );

    // Pre-aborted signal
    const ac = new AbortController();
    ac.abort();
    await assert.rejects(
      () => apiRequest("/api/health", { signal: ac.signal }),
      (err) => err instanceof ApiClientError && err.code === "ABORTED"
    );

    // FormData upload uses 'file' field and does not set manual Content-Type
    let capturedInit = null;
    globalThis.fetch = async (_url, init) => {
      capturedInit = init;
      return new Response(JSON.stringify(validFacialPayload()), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    };
    const fakeFile = new Blob(["fake"], { type: "image/jpeg" });
    const res = await predictFacial(fakeFile);
    assert.equal(res.prediction, "joy");
    assert.ok(capturedInit.body instanceof FormData);
    assert.equal(capturedInit.body.has("file"), true);
    assert.equal(capturedInit.headers["Content-Type"], undefined);

    // predictBehavioral also uses FormData 'file'
    globalThis.fetch = async (_url, init) => {
      capturedInit = init;
      return new Response(JSON.stringify(validBehavioralPayload()), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    };
    const bRes = await predictBehavioral(new Blob(["mp4"], { type: "video/mp4" }));
    assert.equal(bRes.prediction, "TD");
    assert.ok(capturedInit.body instanceof FormData);
    assert.equal(capturedInit.body.has("file"), true);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("client-side mediaValidation enforces image and video bounds", () => {
  assert.equal(validateImageFile({ name: "a.jpg", type: "image/jpeg", size: 100 }).ok, true);
  assert.equal(validateImageFile({ name: "a.png", type: "image/png", size: 100 }).ok, true);
  assert.equal(validateImageFile({ name: "a.jpg", type: "image/jpeg", size: 0 }).ok, false);
  assert.equal(validateImageFile({ name: "a.gif", type: "image/gif", size: 100 }).ok, false);
  assert.equal(
    validateImageFile({ name: "a.jpg", type: "image/jpeg", size: 5 * 1024 * 1024 + 1 }).ok,
    false
  );
  assert.equal(validateImageDimensions(4000, 4000).ok, true);
  assert.equal(validateImageDimensions(4001, 4000).ok, false);

  assert.equal(validateVideoFile({ name: "v.mp4", type: "video/mp4", size: 100 }).ok, true);
  assert.equal(validateVideoFile({ name: "v.mp4", type: "video/mp4", size: 0 }).ok, false);
  assert.equal(validateVideoFile({ name: "v.avi", type: "video/avi", size: 100 }).ok, false);
  assert.equal(
    validateVideoFile({ name: "v.mp4", type: "video/mp4", size: 25 * 1024 * 1024 + 1 }).ok,
    false
  );
  assert.equal(validateVideoMetadata({ duration: 30, width: 1920, height: 1080 }).ok, true);
  assert.equal(validateVideoMetadata({ duration: 30.1, width: 1920, height: 1080 }).ok, false);
  assert.equal(validateVideoMetadata({ duration: 5, width: 4097, height: 1080 }).ok, false);
});

test("capability response validation accepts valid payloads and fails closed on invalid ones", async () => {
  const validHosted = {
    mode: "mock",
    live_available: false,
    facial_available: true,
    behavioral_available: true,
    gradcam_available: false,
    attention_kind: "illustrative",
    uploads_allowed: false,
    sample_demo_available: true,
  };
  assert.equal(validateModelStatusResponse(validHosted).uploads_allowed, false);

  assert.throws(() =>
    validateModelStatusResponse({ ...validHosted, mode: "live" })
  );
  assert.throws(() =>
    validateModelStatusResponse({ ...validHosted, uploads_allowed: "false" })
  );
  assert.throws(() =>
    validateModelStatusResponse({ ...validHosted, attention_kind: "gradcam" })
  );

  const originalFetch = globalThis.fetch;
  try {
    globalThis.fetch = async () =>
      new Response(JSON.stringify({ mode: "mock" }), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    await assert.rejects(
      () => fetchModelStatus(),
      (err) => err instanceof ApiClientError && err.code === "INVALID_RESPONSE"
    );
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("hosted demonstration requests use bodyless POST /api/demo/* without FormData", async () => {
  const originalFetch = globalThis.fetch;
  try {
    const calls = [];
    globalThis.fetch = async (url, init) => {
      calls.push({ url, init });
      const payload = url.includes("facial")
        ? validFacialPayload()
        : validBehavioralPayload();
      return new Response(JSON.stringify(payload), {
        status: 200,
        headers: { "content-type": "application/json" },
      });
    };

    const facial = await runFacialDemo();
    assert.equal(facial.prediction, "joy");
    assert.equal(calls[0].url, "/api/demo/facial");
    assert.equal(calls[0].init.method, "POST");
    assert.equal(calls[0].init.body, undefined);

    const behavioral = await runBehavioralDemo();
    assert.equal(behavioral.prediction, "TD");
    assert.equal(calls[1].url, "/api/demo/behavioral");
    assert.equal(calls[1].init.method, "POST");
    assert.equal(calls[1].init.body, undefined);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
