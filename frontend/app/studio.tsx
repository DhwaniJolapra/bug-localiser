"use client";
import Editor, { loader, OnMount } from "@monaco-editor/react";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../lib/api";

// The editor is served from this app, so it works without internet.
loader.config({ paths: { vs: "/app/vs" } });
const LANG: Record<string, string> = { py: "python", js: "javascript", jsx: "javascript", ts: "typescript", tsx: "typescript", html: "html", css: "css", sql: "sql", json: "json", md: "markdown" };

export default function Studio({ id, target }: { id: number; target?: { path: string; line: number } }) {
  const [files, setFiles] = useState<Record<string, string>>();
  const [tabs, setTabs] = useState<string[]>([]);
  const [path, setPath] = useState("");
  const [find, setFind] = useState("");
  const [focus, setFocus] = useState(false);
  const [error, setError] = useState("");
  const editor = useRef<Parameters<OnMount>[0] | null>(null);
  const marks = useRef<string[]>([]);

  const open = useCallback((p: string) => {
    setPath(p);
    setTabs((t) => (t.includes(p) ? t : [...t, p]));
  }, []);
  useEffect(() => {
    api<Record<string, string>>(`/projects/${id}/files`).then((f) => {
      setFiles(f);
      const first = target && f[target.path] !== undefined ? target.path : Object.keys(f).sort()[0];
      if (first) open(first);
    }).catch((e) => setError(e.message));
  }, [id, target, open]);

  const highlight = useCallback(() => {
    const e = editor.current;
    if (!e) return;
    const line = target?.path === path ? target.line : 0;
    marks.current = e.deltaDecorations(marks.current, line ? [{ range: { startLineNumber: line, startColumn: 1, endLineNumber: line, endColumn: 1 }, options: { isWholeLine: true, className: "hit-line" } }] : []);
    if (line) e.revealLineInCenter(line);
  }, [path, target]);
  useEffect(() => { const t = setTimeout(highlight, 50); return () => clearTimeout(t); }, [highlight]);

  if (error) return <p role="alert" className="text-route">{error}</p>;
  if (!files) return <p className="animate-pulse text-muted">Loading files…</p>;
  const close = (p: string) => {
    const rest = tabs.filter((t) => t !== p);
    setTabs(rest);
    if (p === path) setPath(rest.at(-1) ?? "");
  };
  const dark = document.documentElement.dataset.theme !== "light";

  return (
    <section className={focus ? "fixed inset-0 z-20 flex flex-col bg-ground p-2" : "flex h-[70vh] flex-col"}>
      <div className="flex items-center gap-1 overflow-x-auto border-b border-line">
        {tabs.map((t) => (
          <span key={t} className={`flex shrink-0 items-center border-b-2 ${t === path ? "border-route" : "border-transparent text-muted"}`}>
            <button className="px-2 py-1 font-mono text-xs" onClick={() => setPath(t)}>{t.split("/").pop()}</button>
            <button aria-label={`Close ${t}`} className="px-1" onClick={() => close(t)}>×</button>
          </span>
        ))}
        <button className="ml-auto shrink-0 px-2 py-1 underline" onClick={() => setFocus(!focus)}>{focus ? "Exit focus" : "Focus mode"}</button>
      </div>
      <div className="flex min-h-0 flex-1">
        <nav aria-label="Files" className="w-52 shrink-0 overflow-auto border-r border-line bg-surface">
          <input aria-label="Search files" placeholder="Search files" value={find} onChange={(e) => setFind(e.target.value)} className="w-full border-b border-line bg-transparent p-2" />
          {Object.keys(files).sort().filter((p) => p.toLowerCase().includes(find.toLowerCase())).map((p) => (
            <button key={p} onClick={() => open(p)} className={`block w-full break-all px-2 py-1 text-left font-mono text-xs hover:bg-line ${p === path ? "bg-line" : ""}`}>{p}</button>
          ))}
        </nav>
        <div className="min-w-0 flex-1">
          {path ? (
            <Editor path={path} value={files[path]} language={LANG[path.split(".").pop() ?? ""] ?? "plaintext"} theme={dark ? "vs-dark" : "light"}
              options={{ readOnly: true, minimap: { enabled: false }, fontSize: Number(localStorage.getItem("fontSize") ?? 13), wordWrap: localStorage.getItem("wrap") === "on" ? "on" : "off", automaticLayout: true, scrollBeyondLastLine: false }}
              onMount={(e) => { editor.current = e; marks.current = []; highlight(); }} />
          ) : <p className="p-4 text-muted">Choose a file.</p>}
        </div>
      </div>
    </section>
  );
}
