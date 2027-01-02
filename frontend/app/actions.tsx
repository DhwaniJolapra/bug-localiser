"use client";
import { useCallback, useEffect, useState } from "react";
import { api, Finding } from "../lib/api";

type Item = Finding & { priority: number; why: string; how: string; used_by: number; function: string };
type Task = { id: number; title: string; location: string; status: string };
type Data = {
  verdict: { level: string; title: string; detail: string }; plan: Item[]; closed: Item[]; skipped: string[]; report: string; api: string;
  changes: { compared: boolean; fixed: number; new: number; remaining: number };
};
const STATUS: [string, string][] = [["open", "To do"], ["working", "Working"], ["fixed", "Fixed"], ["ignored", "Ignored"]];
const json = { "Content-Type": "application/json" };
const button = "rounded border border-line px-3 py-2 hover:bg-line";

const save = (name: string, text: string) => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" }));
  a.download = name;
  a.click();
  URL.revokeObjectURL(a.href);
};

export default function Actions({ id, name, onOpen, onUpdated }: { id: number; name: string; onOpen: (path: string, line: number) => void; onUpdated: () => void }) {
  const [data, setData] = useState<Data>();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [view, setView] = useState("open");
  const [title, setTitle] = useState("");
  const [note, setNote] = useState("");

  const load = useCallback(async () => {
    try {
      setData(await api<Data>(`/projects/${id}/report`));
      setTasks((await api<Task[]>(`/projects/${id}/tasks`)).filter((t) => !t.location));
    } catch (e) { setNote((e as Error).message); }
  }, [id]);
  useEffect(() => { load(); }, [load]);
  const run = async (work: () => Promise<unknown>, done = "") => {
    setNote("Working…");
    try { await work(); await load(); setNote(done); } catch (e) { setNote((e as Error).message); }
  };
  const put = (path: string, method: string, body?: object) => api(path, { method, headers: json, body: body && JSON.stringify(body) });

  if (!data) return <p role="status" className="animate-pulse text-muted">{note || "Building your action list…"}</p>;
  const all = [...data.plan, ...data.closed];
  const taskStatus = (s: string) => (s === "new" ? "open" : s);
  const count = (s: string) => all.filter((f) => f.status === s).length + tasks.filter((t) => taskStatus(t.status) === s).length;
  const select = (value: string, label: string, onChange: (v: string) => void, options = STATUS) => (
    <select aria-label={`Status of ${label}`} value={value} onChange={(e) => onChange(e.target.value)} className="no-print rounded border border-line bg-surface p-1">
      {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
    </select>
  );
  const add = () => {
    if (title.trim().length < 3) return;
    run(() => put(`/projects/${id}/tasks`, "POST", { title }));
    setTitle("");
    setView("open");
  };

  return (
    <article>
      <div className={`border-l-8 bg-surface p-5 ${data.verdict.level === "clear" ? "border-line" : "border-route"}`}>
        <p className="text-muted">{name}</p>
        <h2 className="text-3xl font-extrabold">{data.verdict.title}</h2>
        <p>{data.verdict.detail}</p>
        <p className="mt-2 text-muted">
          {data.changes.compared ? `Since the last version: ${data.changes.fixed} no longer found, ${data.changes.new} new, ${data.changes.remaining} still there.` : "Upload a newer version to see your progress."}
        </p>
      </div>

      <div className="no-print my-3 flex flex-wrap items-center gap-2">
        <label className={`${button} cursor-pointer`}>
          Check a new version
          <input type="file" accept=".zip" className="sr-only" onChange={(e) => { const f = e.target.files?.[0]; if (f) run(async () => { await api(`/projects/${id}/version`, { method: "POST", body: f }); onUpdated(); }, "New version checked"); e.target.value = ""; }} />
        </label>
        <button className={button} onClick={() => run(() => api(`/projects/${id}/libraries`, { method: "POST" }), "Libraries checked")} title="Sends package names and versions to osv.dev">Check libraries online</button>
        <select aria-label="Export" value="" className={`${button} bg-surface`} onChange={(e) => {
          const choice = e.target.value;
          if (choice === "pdf") window.print();
          if (choice === "report") save("project-report.md", data.report);
          if (choice === "api") save("API.md", data.api);
          if (choice === "readme") api<{ markdown: string }>(`/projects/${id}/readme`).then((r) => save("README-draft.md", r.markdown)).catch((x) => setNote(x.message));
        }}>
          <option value="" disabled>Export…</option>
          <option value="pdf">Save as PDF</option>
          <option value="report">Report</option>
          <option value="readme">README draft</option>
          <option value="api">API docs</option>
        </select>
        <span role="status" className="text-muted">{note}</span>
      </div>

      <div className="no-print mb-3 flex gap-1 border-b border-line">
        {STATUS.map(([key, label]) => (
          <button key={key} aria-pressed={view === key} onClick={() => setView(key)} className={`border-b-2 px-3 py-2 ${view === key ? "border-route font-semibold" : "border-transparent text-muted"}`}>{label} <span className="font-mono text-xs">{count(key)}</span></button>
        ))}
      </div>

      <ol className="border-l-4 border-line">
        {all.filter((f) => f.status === view).map((f, n) => (
          <li key={f.key + n} className="relative pb-3 pl-5">
            <span className={`absolute -left-[9px] top-3 h-3.5 w-3.5 rounded-full border-[3px] bg-ground ${f.priority <= 3 ? "border-route" : "border-muted"}`} />
            <details open={n === 0}>
              <summary className="cursor-pointer py-2 hover:bg-surface">
                <span className="font-extrabold">{f.kind}</span> <span className="break-all font-mono text-xs text-muted">{f.function && `${f.function}() · `}{f.path}:{f.line}{f.used_by > 0 && ` · called by ${f.used_by}`}</span>
              </summary>
              <p><b>Why:</b> {f.why}</p>
              <p><b>How:</b> {f.how}</p>
              {f.category === "Libraries" ? <a className="underline" href={f.code} target="_blank">Read the advisory</a> : f.code && <pre className="my-2 overflow-x-auto rounded border border-line bg-surface p-3 font-mono text-xs">{f.code}</pre>}
              <div className="no-print flex gap-3">
                {f.category !== "Libraries" && <button className="font-semibold underline" onClick={() => onOpen(f.path, f.line)}>Open in code</button>}
                {select(f.status, f.kind, (v) => run(() => put(`/projects/${id}/findings/${f.key}`, "PUT", { status: v })))}
              </div>
            </details>
          </li>
        ))}
        {tasks.filter((t) => taskStatus(t.status) === view).map((t) => (
          <li key={t.id} className="flex flex-wrap items-center gap-3 py-2 pl-5">
            <span className="font-extrabold">{t.title}</span> <span className="text-muted">added by you</span>
            {select(t.status, t.title, (v) => run(() => put(`/tasks/${t.id}`, "PATCH", { status: v })), [["new", "To do"], ["working", "Working"], ["fixed", "Fixed"]])}
            <button className="no-print text-muted underline" onClick={() => confirm("Delete this task?") && run(() => put(`/tasks/${t.id}`, "DELETE"))}>Delete</button>
          </li>
        ))}
      </ol>
      {!count(view) && <p className="text-muted">Nothing here.</p>}

      <div className="no-print mt-3 flex gap-2">
        <input aria-label="Add your own task" value={title} onChange={(e) => setTitle(e.target.value)} onKeyDown={(e) => e.key === "Enter" && add()} placeholder="Add your own bug or task" className="flex-1 rounded border border-line bg-surface p-2" />
        <button className={button} onClick={add}>Add</button>
      </div>
      <p className="mt-6 text-sm text-muted">Order follows simple rules, and some items may be false alarms. Not checked: {data.skipped.join(" ")}</p>
    </article>
  );
}
