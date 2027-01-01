"use client";
import { useEffect, useState } from "react";
import { api, Dna } from "../lib/api";

function List({ title, items, empty }: { title: string; items: string[]; empty: string }) {
  return (
    <details className="border-b border-line py-2">
      <summary className="cursor-pointer font-semibold">{title} <span className="text-muted">{items.length}</span></summary>
      <ul className="max-h-56 overflow-auto pt-2 font-mono text-xs">
        {items.map((item, n) => <li key={n} className="break-all py-0.5">{item}</li>)}
        {!items.length && <li className="text-muted">{empty}</li>}
      </ul>
    </details>
  );
}

export default function Overview({ id, onFindings }: { id: number; onFindings: () => void }) {
  const [dna, setDna] = useState<Dna>();
  const [error, setError] = useState("");
  const [hidden, setHidden] = useState<string[]>([]);
  useEffect(() => {
    api<Dna>(`/projects/${id}/dna`).then(setDna).catch((e) => setError(e.message));
    setHidden(JSON.parse(localStorage.getItem(`hidden-${id}`) ?? "[]"));
  }, [id]);
  if (error) return <p role="alert" className="mt-4 text-route">{error}</p>;
  if (!dna) return <p className="mt-4 animate-pulse text-muted">Reading the project…</p>;
  const total = Object.values(dna.languages).reduce((a, b) => a + b, 0) || 1;
  const dismiss = (key: string) => {
    const next = [...hidden, key];
    setHidden(next);
    localStorage.setItem(`hidden-${id}`, JSON.stringify(next));
  };
  const go = (target: string) => (target === "checkup" ? onFindings() : document.getElementById(target)?.scrollIntoView({ behavior: "smooth" }));

  return (
    <section id="dna" className="mt-6">
      {dna.suggestions.filter((s) => !hidden.includes(s.id)).map((s) => (
        <div key={s.id} className="mb-2 flex items-center gap-3 border-l-4 border-route bg-surface px-3 py-2">
          <span className="flex-1">{s.text}</span>
          <button className="underline" onClick={() => go(s.target)}>Show me</button>
          <button className="text-muted" onClick={() => dismiss(s.id)}>Dismiss</button>
        </div>
      ))}
      <h2 className="mb-2 mt-4 font-extrabold">Project DNA</h2>
      {Object.entries(dna.languages).map(([name, lines]) => (
        <div key={name} className="mb-1 flex items-center gap-3">
          <span className="w-24">{name}</span>
          <span className="h-2 flex-1 bg-line"><span className="block h-2 bg-route" style={{ width: `${(100 * lines) / total}%` }} /></span>
          <span className="w-24 text-right font-mono text-xs text-muted">{lines} lines</span>
        </div>
      ))}
      <p className="my-2 text-muted">{dna.frameworks.join(", ") || "No known framework detected"} · {dna.test_files} test files</p>
      <List title="API endpoints" items={dna.endpoints.map((e) => `${e.method} ${e.route}  (${e.path}:${e.line})`)} empty="None found" />
      <List title="Database tables" items={dna.tables} empty="None found" />
      <List title="Dependencies" items={dna.dependencies} empty="No dependency file found" />
      <List title="Settings read from the environment" items={dna.env} empty="None found" />
      <List title="Main folders" items={Object.entries(dna.folders).map(([f, n]) => `${f}  (${n} files)`)} empty="None" />
    </section>
  );
}
