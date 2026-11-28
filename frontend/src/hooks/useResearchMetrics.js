import { useCallback, useEffect, useRef, useState } from "react";
import { fetchMetrics } from "../services/apiClient";

export function useResearchMetrics() {
  const [status, setStatus] = useState("loading"); // loading | success | error
  const [metrics, setMetrics] = useState(null);
  const [error, setError] = useState(null);
  const mountedRef = useRef(true);
  const controllerRef = useRef(null);
  const requestIdRef = useRef(0);

  const load = useCallback(async () => {
    const currentId = ++requestIdRef.current;
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;

    if (mountedRef.current) {
      setStatus("loading");
      setError(null);
    }

    try {
      const data = await fetchMetrics({ signal: controller.signal });
      if (!mountedRef.current || requestIdRef.current !== currentId) return;
      setMetrics(data);
      setStatus("success");
    } catch (err) {
      if (!mountedRef.current || requestIdRef.current !== currentId) return;
      if (err?.code === "ABORTED") return;
      setMetrics(null);
      setError(err?.message || "Unable to load research metrics from backend.");
      setStatus("error");
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    load();
    return () => {
      mountedRef.current = false;
      controllerRef.current?.abort();
    };
  }, [load]);

  return { status, metrics, error, retry: load };
}
