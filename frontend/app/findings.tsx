"use client";
import { useCallback, useEffect, useState } from "react";
import { api, Finding } from "../lib/api";

const TABS = ["All", "Secrets", "Security", "Libraries", "Performance", "Quality"];

export default function Findings({ id, onOpen }: { id: number; onOpen: (path: string, line: number) => void }) {
  const [items, setItems] = useState<Finding[]>();
  const [tab, setTab] = useState("All");
  const [closed, setClosed] = useState(false);
  const [note, setNote] = useState("");
  const load = useCallback(() => api<{ findings: Finding[] }>(`/projects/${id}/findings`).then((r) => setItems(r.findings)).catch((e) => setNote(e.message)), [id]);
  useEffect(() => { load(); }, [load]);

  const mark = async (key: string, status: string) => {
    await api(`/projects/${id}/findings/${key}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status }) }).catch((e) => setNote(e.message));
    load();
  };
  const libraries = async () => {
    setNote("Checking…");
    try {
      const r = await api<{ checked: number; found: number }>(`/projects/${id}/libraries`, { method: "POST" });
      setNote(r.checked ? `${r.checked} pinned libraries checked, ${r.found} advisories` : "No exact versions (==) found in requirements.txt");
      load();
    } catch (e) { setNote((e as Error).message); }
  };
  const open = items?.filter((f) => f.status === "open") ?? [];
  const shown = items?.filter((f) => (tab === "All" || f.category === tab) && (closed || f.status === "open")) ?? [];

  return (
    <section id="checkup" className="mt-6">
      <h2 className="mb-2 font-extrabold">Findings <span className="text-muted">{items && `${open.length} open`}</span></h2>
      <div className="mb-3 flex flex-wrap gap-1 border-b border-line">
        {TABS.map((t) => (
          <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)} className={`border-b-2 px-3 py-2 ${tab === t ? "border-route" : "border-transparent text-muted"}`}>
            {t} <span className="font-mono text-xs">{open.filter((f) => t === "All" || f.category === t).length}</span>
          </button>
        ))}
        <label className="ml-auto flex items-center gap-2 text-muted"><input type="checkbox" checked={closed} onChange={(e) => setClosed(e.target.checked)} />Show closed</label>
      </div>
      <button className="rounded border border-line px-3 py-2 hover:bg-line" onClick={libraries}>Check libraries online</button>
      <span className="ml-3 text-muted">Sends package names and versions to osv.dev.</span>
      <p role="status" className="my-2 text-muted">{items ? note : note || "Scanning…"}</p>
      {items && !shown.length && <p className="text-muted">Nothing here. That does not prove the project is secure.</p>}
      {shown.map((f, n) => (
        <details key={f.key + n} className="mb-2 rounded border border-line bg-surface">
          <summary className="cursor-pointer p-3 hover:bg-line">
            <span className="font-semibold">{f.kind}</span> <span className="text-muted">{f.level}{f.status !== "open" && ` · ${f.status}`}</span>
            <span className="block break-all font-mono text-xs text-muted">{f.path}:{f.line}</span>
            <span className="block">{f.message}</span>
          </summary>
          <div className="border-t border-line p-3">
            {f.category === "Libraries" ? <a className="underline" href={f.code} target="_blank">Read the advisory</a> : f.code && <pre className="overflow-x-auto font-mono text-xs">{f.code}</pre>}
            <div className="mt-2 flex gap-4">
              <button className="font-semibold underline" onClick={() => onOpen(f.path, f.line)}>Open in code</button>
              {["fixed", "ignored", "open"].filter((s) => s !== f.status).map((s) => <button key={s} className="underline" onClick={() => mark(f.key, s)}>Mark {s}</button>)}
            </div>
          </div>
        </details>
      ))}
    </section>
  );
}
