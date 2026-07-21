import { useEffect, useRef, useState } from "react";
import { askCopilot, getChatHistory } from "../lib/api";
import { Card, CardHeader, Button, Badge } from "../components/ui/primitives.jsx";
import { Send, FileSearch } from "lucide-react";

const SUGGESTIONS = [
  "Why does PUMP-201 keep failing and what should we do?",
  "What is the confined space gas test interval per the SOP?",
  "What did the Q2 2026 inspection find on TK-08?",
  "Is the Factory Act compliance submission complete?",
];

export default function CopilotPage() {
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    getChatHistory("default").then((res) => {
      const hist = res.data.messages.map((m) => ({
        role: m.role,
        content: m.content,
        citations: m.citations || [],
      }));
      setMessages(hist);
    });
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const send = async (q) => {
    const query = (q ?? question).trim();
    if (!query || loading) return;
    setQuestion("");
    setMessages((prev) => [...prev, { role: "user", content: query, citations: [] }]);
    setLoading(true);
    try {
      const res = await askCopilot(query, "default");
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.data.answer, citations: res.data.citations, grounded: res.data.grounded },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Something went wrong reaching the backend. Is the API running?", citations: [] },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <div className="font-mono text-[11px] text-amber tracking-widest mb-1">MOD-02 // EXPERT KNOWLEDGE COPILOT</div>
        <h1 className="font-display text-2xl font-bold">Ask the Plant a Question</h1>
        <p className="text-muted text-sm mt-1 max-w-2xl">
          RAG-grounded Q&amp;A across every uploaded document. Answers cite their sources —
          if nothing relevant is found, the copilot says so instead of guessing.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            onClick={() => send(s)}
            className="font-mono text-[10px] border border-borderBright text-muted px-2.5 py-1.5 hover:border-teal hover:text-teal"
          >
            {s}
          </button>
        ))}
      </div>

      <Card className="flex flex-col h-[560px]">
        <div ref={scrollRef} className="flex-1 overflow-y-auto space-y-4 pr-1 mb-3">
          {messages.length === 0 && (
            <div className="text-sm text-muted font-mono">
              // ask about any asset, work order, inspection finding or compliance item...
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={m.role === "user" ? "flex justify-end" : ""}>
              <div className={m.role === "user" ? "max-w-[80%] bg-panel2 border border-borderBright px-3.5 py-2.5" : "max-w-[85%]"}>
                <div className={`font-mono text-[9px] tracking-wide mb-1 ${m.role === "user" ? "text-faint" : "text-amber"}`}>
                  {m.role === "user" ? "YOU" : "COPILOT"}
                </div>
                <div className="text-sm leading-relaxed whitespace-pre-wrap">{m.content}</div>
                {m.citations?.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {m.citations.map((c, ci) => (
                      <span
                        key={ci}
                        title={c.snippet}
                        className="font-mono text-[9px] border border-teal text-teal px-1.5 py-0.5 inline-flex items-center gap-1 cursor-help"
                      >
                        <FileSearch size={10} />
                        {c.filename}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {loading && <div className="font-mono text-[11px] text-faint">retrieving from corpus...</div>}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send();
          }}
          className="flex gap-2 border-t border-border pt-3"
        >
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question about plant operations..."
            className="flex-1 bg-panel2 border border-borderBright px-3 py-2.5 text-sm focus:outline-none focus:border-amber"
          />
          <Button type="submit" disabled={loading}>
            <Send size={13} /> ASK
          </Button>
        </form>
      </Card>
    </div>
  );
}
