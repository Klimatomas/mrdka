import { useCallback, useEffect, useState } from "react";
import { api, type City } from "../api";
import { errorMessage } from "../lib/errors";

interface State {
  status: "loading" | "ready" | "error";
  cities: City[];
  error?: string;
}

export function useCities() {
  const [state, setState] = useState<State>({ status: "loading", cities: [] });
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    api
      .getCities(controller.signal)
      .then((cities) => setState({ status: "ready", cities }))
      .catch((err) => {
        if (controller.signal.aborted) return;
        setState((s) => ({
          status: "error",
          cities: s.cities,
          error: errorMessage(err),
        }));
      });
    return () => controller.abort();
  }, [nonce]);

  /** Re-fetch. Keeps showing existing cities (no loading flash) when `quiet`. */
  const refresh = useCallback((quiet = false) => {
    if (!quiet) setState((s) => ({ status: "loading", cities: s.cities }));
    setNonce((n) => n + 1);
  }, []);

  return { ...state, refresh };
}
