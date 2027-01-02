"use client";
import { useCallback, useEffect, useState } from "react";
import { api, Finding } from "../lib/api";

type Result = { compared: boolean; fixed: Finding[]; new: Finding[]; remaining: Finding[] };
const GROUPS = [["fixed", "No longer found"], ["new", "New"], ["remaining", "Still there"]] as const;

export default function Changes({ id, onUpdated }: { id: number; onUpdated: () => void }) {
  const [result, setResult] = useState<Result>();
  const [note, setNote] = useState("");
  const load = useCallback(() => api<Result>(`/projects/${id}/compare`).then(setResult).catch((e) => setNote(e.message)), [id]);
  useEffect(() => { load(); }, [load]);

  const upload = async (file: File) => {
    setNote("Analysing the new version…");
    try {
      await api(`/projects/${id}/version`, { method: "POST", body: file });
      await load();
      onUpdated();
      setNote("");
    } catch (e) { setNote((e as Error).message); }
  };

  return (
    <section>
      <label className="block rounded border border-line bg-surface p-3">
        <span className="font-semibold">Upload a newer ZIP of this project</span>
        <input type="file" accept=".zip" className="mt-2 block" onChange={(e) => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = ""; }} />
      </label>
      <p role="status" className="my-2 text-muted">{note}</p>
      {result && !result.compared && <p className="text-muted">Nothing to compare yet. Change your code, then upload it here.</p>}
      {result?.compared && GROUPS.map(([key, title]) => (
        <div key={key} className="mb-5">
          <h2 className={`border-l-4 pl-2 font-extrabold ${key === "new" ? "border-route" : "border-line"}`}>{title} <span className="text-muted">{result[key].length}</span></h2>
          {result[key].map((f, n) => (
            <p key={f.key + n} className="border-b border-line py-1">{f.kind} <span className="break-all font-mono text-xs text-muted">{f.path}:{f.line}</span></p>
          ))}
        </div>
      ))}
      {result?.compared && <p className="text-muted">“No longer found” means the check no longer flags it, not that the code is proven correct. Library advisories are not compared.</p>}
    </section>
  );
}
