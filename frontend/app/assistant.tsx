"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";

type Turn = { role: "user" | "assistant"; content: string; sources?: { path: string; line: number }[] };
const STARTERS = ["What does this project do?", "Which API endpoints are there and what do they do?", "Explain the most important finding.", "What should I improve first?"];

export default function Assistant({ id, onOpen }: { id: number; onOpen: (path: string, line: number) => void }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { setTurns(JSON.parse(sessionStorage.getItem(`chat-${id}`) ?? "[]")); }, [id]);

  const send = async (question: string) => {
    if (busy || question.trim().length < 3) return;
    setBusy(true);
    setText("");
    const history = turns.map(({ role, content }) => ({ role, content: content.slice(0, 8000) }));
    const asked: Turn[] = [...turns, { role: "user", content: question }];
    setTurns(asked);
    let reply: Turn;
    try {
      const r = await api<{ answer: string; sources: Turn["sources"] }>(`/projects/${id}/ask`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question, history }) });
      reply = { role: "assistant", content: r.answer, sources: r.sources };
    } catch (e) { reply = { role: "assistant", content: (e as Error).message }; }
    const next = [...asked, reply];
    setTurns(next);
    sessionStorage.setItem(`chat-${id}`, JSON.stringify(next));
    setBusy(false);
  };

  return (
    <section>
      {turns.map((t, n) => (
        <div key={n} className={`mb-3 border-l-4 px-3 py-1 ${t.role === "user" ? "border-line font-semibold" : "border-route"}`}>
          <p className="whitespace-pre-wrap">{t.content}</p>
          {t.sources?.map((s) => <button key={s.path + s.line} onClick={() => onOpen(s.path, s.line)} className="mr-3 font-mono text-xs underline">{s.path}:{s.line}</button>)}
        </div>
      ))}
      {busy && <p className="animate-pulse text-muted">Reading the code and thinking. A local model can take a minute.</p>}
      <div className="mb-2 flex flex-wrap gap-2">
        {STARTERS.filter((q) => !turns.some((t) => t.content === q)).map((q) => <button key={q} disabled={busy} onClick={() => send(q)} className="rounded border border-line px-3 py-1 hover:bg-line">{q}</button>)}
      </div>
      <div className="flex gap-2">
        <input aria-label="Your question" value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && send(text)} placeholder="Ask about this project" className="flex-1 rounded border border-line bg-surface p-2" />
        <button disabled={busy} onClick={() => send(text)} className="rounded bg-route px-4 font-extrabold text-ground disabled:opacity-40">Ask</button>
      </div>
      <p className="mt-2 text-muted">Runs on your computer. Answers can be wrong, so check the linked code.</p>
    </section>
  );
}
