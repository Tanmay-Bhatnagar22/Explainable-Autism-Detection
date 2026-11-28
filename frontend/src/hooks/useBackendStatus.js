import { useCallback, useEffect, useRef, useState } from "react";
import { fetchModelStatus } from "../services/apiClient";

export function useBackendStatus() {
  const [status, setStatus] = useState("checking"); // checking | online | offline
  const [modelStatus, setModelStatus] = useState(null);
  const mountedRef = useRef(true);
  const controllerRef = useRef(null);
  const requestIdRef = useRef(0);

  const refresh = useCallback(async () => {
    const currentId = ++requestIdRef.current;
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;

    if (mountedRef.current) {
      setStatus("checking");
    }

    try {
      const data = await fetchModelStatus({ signal: controller.signal });
      if (!mountedRef.current || requestIdRef.current !== currentId) return;
      setModelStatus(data);
      setStatus("online");
    } catch (error) {
      if (!mountedRef.current || requestIdRef.current !== currentId) return;
      if (error?.code === "ABORTED") return;
      setModelStatus(null);
      setStatus("offline");
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    refresh();
    return () => {
      mountedRef.current = false;
      controllerRef.current?.abort();
    };
  }, [refresh]);

  return { status, modelStatus, refresh };
}
