"use client";
import { useCallback, useEffect, useState } from "react";
import { api, Finding } from "../lib/api";

type Item = Finding & { priority: number; why: string; how: string; used_by: number; function: string };
type Data = {
  verdict: { level: string; title: string; detail: string }; plan: Item[]; skipped: string[]; report: string; api: string;
  checklist: { name: string; ok: boolean; detail: string }[];
  changes: { compared: boolean; fixed: number; new: number; remaining: number };
};

const save = (name: string, text: string) => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" }));
  a.download = name;
  a.click();
  URL.revokeObjectURL(a.href);
};

export default function Report({ id, name, onOpen }: { id: number; name: string; onOpen: (path: string, line: number) => void }) {
  const [data, setData] = useState<Data>();
  const [all, setAll] = useState(false);
  const [error, setError] = useState("");
  const load = useCallback(() => api<Data>(`/projects/${id}/report`).then(setData).catch((e) => setError(e.message)), [id]);
  useEffect(() => { load(); }, [load]);
  const fixed = (key: string) =>
    api(`/projects/${id}/findings/${key}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status: "fixed" }) }).then(load).catch((e) => setError(e.message));

  if (error) return <p role="alert" className="text-route">{error}</p>;
  if (!data) return <p className="animate-pulse text-muted">Building the report…</p>;
  const button = "rounded border border-line px-4 py-2 hover:bg-line";
  const heading = "mb-2 mt-8 text-lg font-extrabold";

  return (
    <article>
      <div className={`border-l-8 bg-surface p-5 ${data.verdict.level === "clear" ? "border-line" : "border-route"}`}>
        <p className="text-muted">{name} · {new Date().toLocaleDateString(undefined, { dateStyle: "long" })}</p>
        <h2 className="text-3xl font-extrabold">{data.verdict.title}</h2>
        <p className="mt-1">{data.verdict.detail}</p>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        <button onClick={() => window.print()} className="rounded bg-route px-4 py-2 font-extrabold text-ground">Save as PDF</button>
        <button onClick={() => save("project-report.md", data.report)} className={button}>Download text</button>
        <button onClick={() => save("API.md", data.api)} className={button}>Download API docs</button>
      </div>

      <h3 className={heading}>Fix in this order</h3>
      <ol className="border-l-4 border-line">
        {data.plan.slice(0, all ? undefined : 5).map((f, n) => (
          <li key={f.key + n} className="relative pb-5 pl-6">
            <span className={`absolute -left-[9px] top-1 h-3.5 w-3.5 rounded-full border-[3px] bg-ground ${f.priority <= 3 ? "border-route" : "border-muted"}`} />
            <p className="font-extrabold">{n + 1}. {f.kind}</p>
            <p className="break-all font-mono text-xs text-muted">{f.function && `${f.function}() · `}{f.path}:{f.line}{f.used_by > 0 && ` · called by ${f.used_by}`}</p>
            <p className="mt-1"><b>Why:</b> {f.why}</p>
            <p><b>How:</b> {f.how}</p>
            <button className="mr-4 font-semibold underline" onClick={() => onOpen(f.path, f.line)}>Open in code</button>
            <button className="mr-4 underline" onClick={() => fixed(f.key)}>Mark fixed</button>
            <button className="underline" onClick={(e) => { const b = e.currentTarget; api(`/projects/${id}/tasks`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: f.kind, location: `${f.path}:${f.line}` }) }).then(() => { b.textContent = "On the board"; }).catch((x) => setError(x.message)); }}>Add to board</button>
          </li>
        ))}
      </ol>
      {!data.plan.length && <p className="text-muted">Nothing to fix from these checks.</p>}
      {data.plan.length > 5 && <button className={`no-print ${button}`} onClick={() => setAll(!all)}>{all ? "Show the top 5" : `Show all ${data.plan.length}`}</button>}
      <p className="mt-2 text-muted">Ordered by simple rules: security first, then likely mistakes, then upkeep. Some items may be false alarms.</p>

      <h3 className={heading}>Since the last version</h3>
      {data.changes.compared ? (
        <p><b>{data.changes.fixed}</b> no longer found · <b>{data.changes.new}</b> new · <b>{data.changes.remaining}</b> still there</p>
      ) : <p className="text-muted">Upload a newer copy under Changes to see your progress.</p>}

      <h3 className={heading}>Checklist</h3>
      {data.checklist.map((c) => <p key={c.name} className="border-b border-line py-1"><b>{c.ok ? "Pass" : "Check"}</b> · {c.name} <span className="text-muted">({c.detail})</span></p>)}

      <h3 className={heading}>What was not checked</h3>
      <ul className="text-muted">{data.skipped.map((s) => <li key={s}>{s}</li>)}</ul>
    </article>
  );
}
