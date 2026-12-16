import { useCallback, useRef, useState } from "react";
import { api, type Tone } from "../api";
import { errorMessage } from "../lib/errors";

export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  text: string;
}

interface Options {
  tone: Tone;
  onReply?: () => void;
}

export function useChat({ tone, onReply }: Options) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const conversationId = useRef<string | null>(null);
  const nextId = useRef(0);
  const busy = useRef(false);
  const failedText = useRef<string | null>(null);

  const post = useCallback(
    async (text: string) => {
      busy.current = true;
      setPending(true);
      setError(null);
      try {
        const res = await api.sendChat(text, conversationId.current, tone);
        conversationId.current = res.conversation_id;
        failedText.current = null;
        setMessages((m) => [
          ...m,
          { id: nextId.current++, role: "assistant", text: res.reply },
        ]);
        onReply?.();
      } catch (err) {
        failedText.current = text;
        setError(errorMessage(err));
      } finally {
        busy.current = false;
        setPending(false);
      }
    },
    [tone, onReply],
  );

  const send = useCallback(
    (raw: string) => {
      const text = raw.trim();
      if (!text || busy.current) return false;
      setMessages((m) => [...m, { id: nextId.current++, role: "user", text }]);
      void post(text);
      return true;
    },
    [post],
  );

  /** Re-send the failed message without adding a second copy to the log. */
  const retry = useCallback(() => {
    if (failedText.current && !busy.current) void post(failedText.current);
  }, [post]);

  return { messages, pending, error, send, retry };
}
