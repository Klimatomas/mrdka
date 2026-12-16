import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import type { City, Weather } from "./api";

const weather = (id: number, name: string): Weather => ({
  id, name, country: "CZ", description: "light rain", icon: "10d",
  temp: 12.6, feels_like: 11.2, temp_min: 10.4, temp_max: 14.5,
  pressure: 1012, humidity: 80, wind_speed: 3.2, wind_deg: 200,
  visibility: 10000, sunrise: "07:10", sunset: "16:00", units: "metric",
});
const cities: City[] = [
  { id: 1, name: "Prague", searches: 1, weather: weather(1, "Prague") },
  { id: 2, name: "Atlantis", searches: 0, weather: null },
];

const json = (body: unknown, status = 200) =>
  Promise.resolve(new Response(JSON.stringify(body), { status }));

type Handler = (url: string, init?: RequestInit) => Promise<Response>;
function mockFetch(handler: Handler) {
  const fn = vi.fn(handler);
  vi.stubGlobal("fetch", fn);
  return fn;
}

describe("cities", () => {
  it("renders cities, rounds temperatures and shows unavailable card", async () => {
    mockFetch(() => json(cities));
    render(<App />);
    expect(screen.getByRole("status")).toHaveTextContent(/loading/i);
    expect(await screen.findByRole("heading", { name: "Prague" })).toBeInTheDocument();
    expect(screen.getByText("13°C")).toBeInTheDocument();
    expect(screen.getByRole("article", { name: "Atlantis weather unavailable" })).toBeInTheDocument();
  });

  it("shows an error and recovers on retry", async () => {
    let calls = 0;
    mockFetch(() => (calls++ === 0 ? json({ detail: "Boom" }, 500) : json(cities)));
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Boom");
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("heading", { name: "Prague" })).toBeInTheDocument();
  });

  it("shows an empty state", async () => {
    mockFetch(() => json([]));
    render(<App />);
    expect(await screen.findByText(/no cities saved/i)).toBeInTheDocument();
  });
});

describe("assistant", () => {
  const open = async () => {
    await userEvent.click(screen.getByRole("button", { name: /open weather assistant/i }));
    return screen.getByRole("textbox", { name: "Your message" });
  };

  it("reuses conversation_id and refreshes cities after a reply", async () => {
    const chatBodies: Record<string, unknown>[] = [];
    const fetchMock = mockFetch((url, init) => {
      if (url === "/api/chat") {
        chatBodies.push(JSON.parse(init!.body as string));
        return json({ reply: `reply ${chatBodies.length}`, conversation_id: "abc" });
      }
      return json(cities);
    });
    render(<App />);
    await screen.findByRole("heading", { name: "Prague" });
    const box = await open();
    expect(box).toHaveFocus();

    await userEvent.type(box, "Hi{Enter}");
    expect(await screen.findByText("reply 1")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Flirty", pressed: false }));
    await userEvent.type(box, "  again {Enter}");
    expect(await screen.findByText("reply 2")).toBeInTheDocument();

    expect(chatBodies).toEqual([
      { message: "Hi", conversation_id: null, tone: "friendly" },
      { message: "again", conversation_id: "abc", tone: "flirty" },
    ]);
    const cityCalls = fetchMock.mock.calls.filter(([u]) => String(u).startsWith("/api/cities"));
    expect(cityCalls.length).toBe(3);
    expect(localStorage.getItem("assistant-tone")).toBe("flirty");
  });

  it("ignores blank input", async () => {
    const fetchMock = mockFetch(() => json(cities));
    render(<App />);
    await screen.findByRole("heading", { name: "Prague" });
    const box = await open();
    await userEvent.type(box, "   {Enter}");
    expect(fetchMock.mock.calls.some(([u]) => u === "/api/chat")).toBe(false);
  });

  it("shows failure, retries without duplicating the user message", async () => {
    let chats = 0;
    mockFetch((url) => {
      if (url === "/api/chat") {
        return chats++ === 0
          ? json({ detail: "OpenAI is down" }, 502)
          : json({ reply: "all good", conversation_id: "abc" });
      }
      return json(cities);
    });
    render(<App />);
    await screen.findByRole("heading", { name: "Prague" });
    await userEvent.type(await open(), "Weather?{Enter}");
    expect(await screen.findByText("OpenAI is down")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByText("all good")).toBeInTheDocument();
    expect(screen.getAllByText("Weather?")).toHaveLength(1);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("closes on Escape and returns focus to the launcher", async () => {
    mockFetch(() => json(cities));
    render(<App />);
    await screen.findByRole("heading", { name: "Prague" });
    await open();
    await userEvent.keyboard("{Escape}");
    const launcher = screen.getByRole("button", { name: /open weather assistant/i });
    await waitFor(() => expect(launcher).toHaveFocus());
  });
});
