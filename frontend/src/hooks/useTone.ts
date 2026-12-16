import { useCallback, useState } from "react";
import type { Tone } from "../api";

const STORAGE_KEY = "assistant-tone";

function storedTone(): Tone {
  try {
    return localStorage.getItem(STORAGE_KEY) === "flirty" ? "flirty" : "friendly";
  } catch {
    return "friendly"; // storage can be blocked by the browser
  }
}

/** The assistant's tone, remembered in this browser. */
export function useTone() {
  const [tone, setTone] = useState<Tone>(storedTone);

  const toggleTone = useCallback(() => {
    const next: Tone = tone === "flirty" ? "friendly" : "flirty";
    setTone(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // not remembered, but still applies to this visit
    }
  }, [tone]);

  return { tone, toggleTone };
}
