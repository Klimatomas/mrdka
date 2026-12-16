import type { ChatResponse, City, Tone, Units, Weather } from "./types";

export class ApiError extends Error {
  readonly status: number;
  readonly detail: unknown;

  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : `Request failed (${status})`);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(
  path: string,
  init: RequestInit & { signal?: AbortSignal } = {},
): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init.body ? { "Content-Type": "application/json" } : {}),
    },
  });
  if (!res.ok) {
    let detail: unknown = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      // non-JSON error body: keep the status text
    }
    throw new ApiError(res.status, detail);
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

export const api = {
  getCities: (signal?: AbortSignal, search = "") =>
    request<City[]>(`/api/cities?search=${encodeURIComponent(search)}`, { signal }),

  getWeather: (city: string, units: Units = "metric", signal?: AbortSignal) =>
    request<Weather>(
      `/api/weather?city=${encodeURIComponent(city)}&units=${units}`,
      { signal },
    ),

  sendChat: (
    message: string,
    conversationId: string | null,
    tone: Tone,
    signal?: AbortSignal,
  ) =>
    request<ChatResponse>("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message, conversation_id: conversationId, tone }),
      signal,
    }),
};
