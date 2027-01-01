"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";

export default function Docs({ id }: { id: number }) {
  const [text, setText] = useState("");
  const [note, setNote] = useState("");
  useEffect(() => {
    api<{ markdown: string }>(`/projects/${id}/readme`).then((r) => setText(r.markdown)).catch((e) => setNote(e.message));
  }, [id]);
  const download = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" }));
    a.download = "README.md";
    a.click();
    URL.revokeObjectURL(a.href);
  };
  return (
    <section>
      <p className="mb-2 text-muted">A README draft from what was detected. Fill in the TODO lines and check the rest.</p>
      <textarea aria-label="README draft" value={text} onChange={(e) => setText(e.target.value)} className="h-96 w-full rounded border border-line bg-surface p-3 font-mono text-xs" />
      <button onClick={download} disabled={!text} className="rounded bg-route px-4 py-2 font-extrabold text-ground">Download README.md</button>
      <button onClick={() => navigator.clipboard.writeText(text).then(() => setNote("Copied"))} className="ml-2 rounded border border-line px-4 py-2 hover:bg-line">Copy</button>
      <span role="status" className="ml-3 text-muted">{note}</span>
    </section>
  );
}
