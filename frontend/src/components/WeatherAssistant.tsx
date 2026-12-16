import { FlameIcon, MessageCircleIcon, SendIcon } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useChat } from "../hooks/useChat";
import { useTone } from "../hooks/useTone";

const focusRing =
  "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600";

export default function WeatherAssistant({ onReply }: { onReply?: () => void }) {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const { tone, toggleTone } = useTone();
  const flirty = tone === "flirty";
  const { messages, pending, error, send, retry } = useChat({ tone, onReply });
  const inputRef = useRef<HTMLInputElement>(null);
  const launcherRef = useRef<HTMLButtonElement>(null);
  const logRef = useRef<HTMLDivElement>(null);
  const wasOpen = useRef(false);

  useEffect(() => {
    if (open) inputRef.current?.focus();
    else if (wasOpen.current) launcherRef.current?.focus();
    wasOpen.current = open;
  }, [open]);

  useEffect(() => {
    const el = logRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, pending, error]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (send(input)) setInput("");
  };

  if (!open) {
    return (
      <button
        ref={launcherRef}
        type="button"
        aria-label="Open weather assistant"
        onClick={() => setOpen(true)}
        className={`fixed bottom-6 right-6 bg-blue-600 text-white rounded-full p-4 shadow-lg cursor-pointer ${focusRing}`}
      >
        <MessageCircleIcon aria-hidden="true" className="w-6 h-6" />
      </button>
    );
  }

  return (
    <section
      aria-labelledby="assistant-title"
      onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
      className="fixed bottom-6 right-6 w-96 max-w-[calc(100vw-2rem)] bg-white rounded-xl shadow-lg overflow-hidden"
    >
      <div className="bg-gradient-to-r from-blue-500 to-blue-600 px-4 py-3 text-white flex items-center gap-2">
        <h2 id="assistant-title" className="font-bold mr-auto">
          Weather assistant
        </h2>
        <button
          type="button"
          aria-pressed={flirty}
          onClick={toggleTone}
          className={`flex items-center gap-1 rounded-full px-3 py-1 text-sm ${
            flirty ? "bg-white text-rose-700 font-semibold" : "hover:bg-white/20"
          } ${focusRing}`}
        >
          <FlameIcon aria-hidden="true" className="w-4 h-4" />
          Flirty
        </button>
        <button
          type="button"
          onClick={() => setOpen(false)}
          className={`rounded px-2 text-sm hover:bg-white/20 ${focusRing}`}
        >
          Close
        </button>
      </div>

      <div
        ref={logRef}
        role="log"
        aria-live="polite"
        aria-label="Conversation"
        className="h-80 overflow-y-auto p-4 space-y-2"
      >
        {messages.map((m) => (
          <div
            key={m.id}
            className={
              m.role === "user"
                ? "bg-blue-50 p-2 rounded-lg ml-8"
                : "bg-gray-50 p-2 rounded-lg mr-8"
            }
          >
            <span className="sr-only">{m.role === "user" ? "You: " : "Assistant: "}</span>
            {m.text}
          </div>
        ))}
        {pending && (
          <div className="bg-gray-50 p-2 rounded-lg mr-8 text-gray-500" role="status">
            <span className="sr-only">Assistant is typing</span>
            <span aria-hidden="true" className="animate-pulse">
              ● ● ●
            </span>
          </div>
        )}
        {error && (
          <div role="alert" className="bg-red-50 text-red-800 p-2 rounded-lg text-sm">
            <p>{error}</p>
            <button
              type="button"
              onClick={retry}
              disabled={pending}
              className={`mt-1 underline font-medium ${focusRing}`}
            >
              Retry
            </button>
          </div>
        )}
      </div>

      <form onSubmit={submit} className="flex gap-2 p-3 border-t border-gray-200">
        <label htmlFor="assistant-input" className="sr-only">
          Your message
        </label>
        <input
          id="assistant-input"
          ref={inputRef}
          className={`flex-1 border border-gray-200 rounded-lg px-3 py-2 text-sm ${focusRing}`}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          maxLength={2000}
          autoComplete="off"
          placeholder="Ask about the weather..."
        />
        <button
          type="submit"
          aria-label="Send message"
          disabled={pending || !input.trim()}
          className={`bg-blue-600 text-white rounded-lg p-2 disabled:opacity-50 ${focusRing}`}
        >
          <SendIcon aria-hidden="true" className="w-5 h-5" />
        </button>
      </form>
    </section>
  );
}
