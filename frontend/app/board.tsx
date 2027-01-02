"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";

type Task = { id: number; title: string; location: string; status: string };
const COLUMNS = [["new", "New"], ["working", "Working"], ["fixed", "Fixed"]];
const json = { "Content-Type": "application/json" };

export default function Board({ id }: { id: number }) {
  const [tasks, setTasks] = useState<Task[]>();
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");
  const load = useCallback(() => api<Task[]>(`/projects/${id}/tasks`).then(setTasks).catch((e) => setError(e.message)), [id]);
  useEffect(() => { load(); }, [load]);
  const send = (path: string, method: string, body?: object) =>
    api(path, { method, headers: json, body: body && JSON.stringify(body) }).then(load).catch((e) => setError(e.message));
  const add = () => { if (title.trim().length >= 3) { send(`/projects/${id}/tasks`, "POST", { title }); setTitle(""); } };

  return (
    <section>
      <div className="mb-4 flex gap-2">
        <input aria-label="New bug" value={title} onChange={(e) => setTitle(e.target.value)} onKeyDown={(e) => e.key === "Enter" && add()} placeholder="Describe a bug or task" className="flex-1 rounded border border-line bg-surface p-2" />
        <button onClick={add} className="rounded bg-route px-4 font-extrabold text-ground">Add</button>
      </div>
      <p role="alert" className="text-route">{error}</p>
      {!tasks && <p className="animate-pulse text-muted">Loading…</p>}
      <div className="grid gap-4 md:grid-cols-3">
        {COLUMNS.map(([key, name]) => (
          <div key={key}>
            <h2 className="mb-2 border-b-4 border-line pb-1 font-extrabold">{name} <span className="text-muted">{tasks?.filter((t) => t.status === key).length}</span></h2>
            {tasks?.filter((t) => t.status === key).map((t) => (
              <div key={t.id} className="mb-2 rounded border border-line bg-surface p-3">
                <p className="break-words font-semibold">{t.title}</p>
                {t.location && <p className="break-all font-mono text-xs text-muted">{t.location}</p>}
                <select aria-label={`Status of ${t.title}`} value={t.status} onChange={(e) => send(`/tasks/${t.id}`, "PATCH", { status: e.target.value })} className="mt-2 rounded border border-line bg-surface p-1">
                  {COLUMNS.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
                </select>
                <button className="ml-3 text-muted underline" onClick={() => confirm("Delete this task?") && send(`/tasks/${t.id}`, "DELETE")}>Delete</button>
              </div>
            ))}
          </div>
        ))}
      </div>
    </section>
  );
}
