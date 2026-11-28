import { useCallback, useEffect, useRef, useState } from "react";
import { RefreshCw, Wifi, WifiOff } from "lucide-react";
import { fetchHealth, fetchModelStatus } from "../../services/apiClient";
import { Badge } from "../ui/Badge";

export function BackendStatusBadge() {
  const [state, setState] = useState({
    status: "checking", // checking | online | offline
    mode: null,
    errorMessage: null,
  });
  const mountedRef = useRef(true);
  const controllerRef = useRef(null);
  const requestIdRef = useRef(0);

  const checkBackend = useCallback(async () => {
    const currentId = ++requestIdRef.current;
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;

    if (mountedRef.current) {
      setState((prev) => ({ ...prev, status: "checking", errorMessage: null }));
    }
    try {
      const [health, modelStatus] = await Promise.all([
        fetchHealth({ signal: controller.signal }),
        fetchModelStatus({ signal: controller.signal }),
      ]);
      if (!mountedRef.current || requestIdRef.current !== currentId) return;
      if (health?.status === "ok") {
        setState({
          status: "online",
          mode: modelStatus?.mode || "mock",
          errorMessage: null,
        });
      } else {
        setState({
          status: "offline",
          mode: null,
          errorMessage: "Unexpected backend health response.",
        });
      }
    } catch (error) {
      if (!mountedRef.current || requestIdRef.current !== currentId) return;
      if (error?.code === "ABORTED") return;
      setState({
        status: "offline",
        mode: null,
        errorMessage: error?.message || "Backend unavailable.",
      });
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    checkBackend();
    return () => {
      mountedRef.current = false;
      controllerRef.current?.abort();
    };
  }, [checkBackend]);

  if (state.status === "checking") {
    return (
      <Badge variant="default" aria-live="polite">
        <RefreshCw className="h-3 w-3 animate-spin" aria-hidden="true" />
        <span>Checking backend…</span>
      </Badge>
    );
  }

  if (state.status === "online") {
    return (
      <Badge variant="primary" aria-live="polite">
        <Wifi className="h-3 w-3" aria-hidden="true" />
        <span>API Connected · {state.mode === "mock" ? "Mock Mode" : state.mode}</span>
      </Badge>
    );
  }

  return (
    <div className="inline-flex items-center gap-1.5" aria-live="polite">
      <Badge variant="danger" title={state.errorMessage || "Backend offline"}>
        <WifiOff className="h-3 w-3" aria-hidden="true" />
        <span>Backend Offline</span>
      </Badge>
      <button
        type="button"
        onClick={() => checkBackend()}
        className="rounded px-1.5 py-0.5 text-xs font-medium text-[#0F766E] hover:bg-[#F1F5F9] cursor-pointer"
        aria-label="Retry backend connection"
      >
        Retry
      </button>
    </div>
  );
}
