"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";

type Data = { checklist: { name: string; ok: boolean; detail: string }[]; categories: Record<string, number>; files: [string, number][]; report: string; api: string };

function Bars({ title, rows }: { title: string; rows: [string, number][] }) {
  const most = Math.max(1, ...rows.map((r) => r[1]));
  return (
    <div className="mb-6">
      <h2 className="mb-2 font-extrabold">{title}</h2>
      {rows.map(([name, count]) => (
        <div key={name} className="mb-1 flex items-center gap-3">
          <span className="w-52 truncate font-mono text-xs" title={name}>{name}</span>
          <span className="h-2 flex-1 bg-line"><span className="block h-2 bg-route" style={{ width: `${(100 * count) / most}%` }} /></span>
          <span className="w-8 text-right font-mono text-xs">{count}</span>
        </div>
      ))}
      {!rows.length && <p className="text-muted">No open findings.</p>}
    </div>
  );
}

const save = (name: string, text: string) => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" }));
  a.download = name;
  a.click();
  URL.revokeObjectURL(a.href);
};

export default function Report({ id }: { id: number }) {
  const [data, setData] = useState<Data>();
  const [error, setError] = useState("");
  useEffect(() => { api<Data>(`/projects/${id}/report`).then(setData).catch((e) => setError(e.message)); }, [id]);
  if (error) return <p role="alert" className="text-route">{error}</p>;
  if (!data) return <p className="animate-pulse text-muted">Building the report…</p>;
  return (
    <section>
      <h2 className="mb-2 font-extrabold">Release checklist <span className="text-muted">{data.checklist.filter((c) => c.ok).length} of {data.checklist.length}</span></h2>
      <ul className="mb-6">
        {data.checklist.map((c) => (
          <li key={c.name} className={`border-b border-line border-l-4 px-3 py-2 ${c.ok ? "border-l-line" : "border-l-route"}`}>
            <span className="font-semibold">{c.ok ? "Pass" : "Check"}</span> · {c.name} <span className="text-muted">({c.detail})</span>
          </li>
        ))}
      </ul>
      <Bars title="Open findings by type" rows={Object.entries(data.categories)} />
      <Bars title="Files with the most findings" rows={data.files} />
      <button onClick={() => save("project-report.md", data.report)} className="rounded bg-route px-4 py-2 font-extrabold text-ground">Download report</button>
      <button onClick={() => save("API.md", data.api)} className="ml-2 rounded border border-line px-4 py-2 hover:bg-line">Download API docs</button>
    </section>
  );
}
