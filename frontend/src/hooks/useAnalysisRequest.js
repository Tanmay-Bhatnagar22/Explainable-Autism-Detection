import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Manage async analysis submission with cancellation, duplicate prevention,
 * stale-response protection, and unmount safety.
 */
export function useAnalysisRequest(submitFn) {
  const [status, setStatus] = useState("idle"); // idle | loading | success | error
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [isNetworkError, setIsNetworkError] = useState(false);

  const mountedRef = useRef(true);
  const controllerRef = useRef(null);
  const requestIdRef = useRef(0);
  const inFlightRef = useRef(false);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      controllerRef.current?.abort();
    };
  }, []);

  const reset = useCallback(() => {
    requestIdRef.current += 1;
    controllerRef.current?.abort();
    controllerRef.current = null;
    inFlightRef.current = false;
    if (mountedRef.current) {
      setStatus("idle");
      setResult(null);
      setError(null);
      setIsNetworkError(false);
    }
  }, []);

  const run = useCallback(
    async (arg) => {
      if (inFlightRef.current) {
        return null;
      }

      const currentId = ++requestIdRef.current;
      controllerRef.current?.abort();
      const controller = new AbortController();
      controllerRef.current = controller;
      inFlightRef.current = true;

      setStatus("loading");
      setError(null);
      setIsNetworkError(false);

      try {
        const data =
          arg !== undefined
            ? await submitFn(arg, { signal: controller.signal })
            : await submitFn({ signal: controller.signal });
        if (!mountedRef.current || requestIdRef.current !== currentId) {
          return null;
        }
        inFlightRef.current = false;
        setResult(data);
        setStatus("success");
        return data;
      } catch (err) {
        if (!mountedRef.current || requestIdRef.current !== currentId) {
          return null;
        }
        inFlightRef.current = false;
        if (err?.code === "ABORTED") {
          setStatus("idle");
          return null;
        }
        setResult(null);
        setError(err?.message || "Analysis request failed.");
        setIsNetworkError(Boolean(err?.isNetworkError));
        setStatus("error");
        return null;
      }
    },
    [submitFn]
  );

  return {
    status,
    result,
    error,
    isNetworkError,
    run,
    reset,
  };
}
