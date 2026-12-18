import { useEffect, useRef, useState } from "react";
import { health, streamEvents } from "./api";
import { Icon } from "./components/Icons";
import Sidebar from "./components/Sidebar";
import TurnView from "./components/TurnView";
import type { ServerEvent, Turn } from "./types";
import "./App.css";

const EXAMPLES = [
  { icon: "database", agent: "SQL ajanı", text: "Geçen ay markete ne kadar harcadım?" },
  { icon: "doc", agent: "Sözleşme ajanı", text: "Kredi kartı yıllık aidatı iade edilir mi?" },
  { icon: "layers", agent: "İki ajan birlikte", text: "Bu ay KMH'den ne kadar kullandım, faizi nasıl işliyor?" },
  { icon: "bolt", agent: "İşlem ajanı", text: "Kredi kartımı geçici olarak kapat" },
];

export default function App() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [threadId, setThreadId] = useState<string | null>(null);
  const [online, setOnline] = useState<boolean | null>(null);
  const nextId = useRef(1);
  const threadEnd = useRef<HTMLDivElement>(null);

  const busy = turns.some((t) => t.status === "running" || t.status === "awaiting");

  useEffect(() => {
    health().then(setOnline);
  }, []);

  useEffect(() => {
    threadEnd.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns]);

  function update(id: number, change: (turn: Turn) => Turn) {
    setTurns((prev) => prev.map((t) => (t.id === id ? change(t) : t)));
  }

  function handle(id: number, event: ServerEvent) {
    switch (event.type) {
      case "thread":
        setThreadId(event.thread_id);
        break;
      case "step":
        update(id, (t) => ({
          ...t,
          route: event.route ?? t.route,
          steps: [...t.steps, { node: event.node, label: event.label }],
        }));
        break;
      case "token":
        update(id, (t) => ({ ...t, answer: t.answer + event.text }));
        break;
      case "approval":
        update(id, (t) => ({ ...t, status: "awaiting", approval: { summary: event.summary, action: event.action } }));
        break;
      case "done":
        update(id, (t) => ({
          ...t,
          status: "done",
          answer: event.answer || t.answer,
          route: event.route ?? t.route,
          sql: event.sql,
          columns: event.columns,
          rows: event.rows,
          sources: event.sources,
          latencyMs: event.latency_ms,
        }));
        setOnline(true);
        break;
      case "error":
        update(id, (t) => ({ ...t, status: "error", error: event.message }));
        break;
    }
  }

  async function run(id: number, path: string, body: unknown) {
    try {
      await streamEvents(path, body, (event) => handle(id, event));
    } catch (e) {
      const message = e instanceof Error ? e.message : "Beklenmeyen bir hata oluştu.";
      update(id, (t) => ({ ...t, status: "error", error: message }));
      setOnline(false);
    }
  }

  function submit(text: string) {
    const question = text.trim();
    if (question.length < 2 || busy) return;
    const id = nextId.current++;
    setTurns((prev) => [...prev, { id, question, steps: [], answer: "", status: "running" }]);
    setInput("");
    run(id, "/chat", { question, thread_id: threadId });
  }

  function decide(turn: Turn, approved: boolean) {
    if (!threadId) return;
    update(turn.id, (t) => ({
      ...t,
      status: "running",
      approval: t.approval && { ...t.approval, decision: approved ? "approved" : "rejected" },
    }));
    run(turn.id, "/chat/resume", { thread_id: threadId, approved });
  }

  function reset() {
    setTurns([]);
    setThreadId(null);
  }

  return (
    <div className="app">
      <Sidebar onNewChat={reset} canReset={turns.length > 0 && !busy} />

      <main className="chat">
        <header className="topbar">
          <h1>{turns.length ? turns[0].question : "Yeni sohbet"}</h1>
          <span className={`status ${online === null ? "checking" : online ? "online" : "offline"}`}>
            <i /> {online === null ? "Bağlanıyor" : online ? "Ajanlar hazır" : "API'ye ulaşılamıyor"}
          </span>
        </header>

        <div className="thread">
          {turns.length === 0 && (
            <section className="hero">
              <span className="hero-badge"><Icon name="shield" size={14} /> Tamamen yerel · veriler dışarı çıkmaz</span>
              <h2>
                Hesabınızı sorun, sözleşmeyi sorun,
                <br />
                <em>işleminizi onayınızla yaptırın.</em>
              </h2>
              <p>Bir yönlendirici ve üç uzman ajan: hesap verisi için SQL, kurallar için sözleşme, işlemler için onaylı aksiyon.</p>
              <div className="examples">
                {EXAMPLES.map((ex) => (
                  <button key={ex.text} className="example" onClick={() => submit(ex.text)}>
                    <span className="example-icon"><Icon name={ex.icon} size={17} /></span>
                    <span className="example-body">
                      <strong>{ex.agent}</strong>
                      <span>{ex.text}</span>
                    </span>
                  </button>
                ))}
              </div>
            </section>
          )}

          {turns.map((turn) => (
            <TurnView key={turn.id} turn={turn} onDecide={(approved) => decide(turn, approved)} />
          ))}
          <div ref={threadEnd} />
        </div>

        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault();
            submit(input);
          }}
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={busy ? "Ajanlar çalışıyor…" : "Bir soru sorun ya da işlem isteyin…"}
            maxLength={500}
            disabled={busy}
          />
          <button type="submit" className="send" disabled={busy || input.trim().length < 2} aria-label="Gönder">
            <Icon name="send" size={18} />
          </button>
        </form>
        <p className="disclaimer">Demo: sahte müşteri verisiyle çalışır. Sözleşme cevapları hukuki tavsiye değildir.</p>
      </main>
    </div>
  );
}
