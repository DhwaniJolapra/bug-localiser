"use client";
import { Command } from "cmdk";
import { Bell, FolderPlus, PanelLeft, Search, SunMoon, Trash2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, Finding, Investigation, Summary } from "../lib/api";

const when = (s: string) => new Date(s.replace(" ", "T") + "Z").toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
const title = (i: Investigation) => i.report.trim().split("\n").pop()!.slice(0, 90);
const btn = "flex items-center gap-2 rounded border border-line px-3 py-2 hover:bg-line";

export default function Home() {
  const [data, setData] = useState<Summary>();
  const [message, setMessage] = useState("");
  const [project, setProject] = useState<number>();
  const [open, setOpen] = useState<number>();
  const [report, setReport] = useState("");
  const [busy, setBusy] = useState(false);
  const [side, setSide] = useState(true);
  const [palette, setPalette] = useState(false);
  const [notes, setNotes] = useState(false);
  const file = useRef<HTMLInputElement>(null);

  const load = useCallback(() => api<Summary>("/summary").then(setData).catch((e) => setMessage(e.message)), []);
  useEffect(() => {
    load();
    const key = (e: KeyboardEvent) => { if ((e.metaKey || e.ctrlKey) && e.key === "k") { e.preventDefault(); setPalette((v) => !v); } };
    addEventListener("keydown", key);
    return () => removeEventListener("keydown", key);
  }, [load]);

  async function run(work: () => Promise<unknown>, done: string) {
    setBusy(true); setMessage("Working…");
    try { await work(); await load(); setMessage(done); } catch (e) { setMessage((e as Error).message); }
    setBusy(false);
  }
  const upload = (f: File) => run(async () => {
    const made = await api<{ id: number }>(`/projects?name=${encodeURIComponent(f.name.replace(/\.zip$/i, ""))}`, { method: "POST", body: f });
    setProject(made.id);
  }, "Project added");
  const current = data?.projects.find((p) => p.id === project) ?? data?.projects[0];
  const [findings, setFindings] = useState<Finding[]>();
  const id = current?.id;
  useEffect(() => {
    setFindings(undefined);
    let stale = false;
    if (id) api<{ findings: Finding[] }>(`/projects/${id}/checkup`).then((r) => !stale && setFindings(r.findings)).catch((e) => setMessage(e.message));
    return () => { stale = true; };
  }, [id]);
  const investigate = () => current && run(async () => {
    const made = await api<{ id: number }>(`/projects/${current.id}/investigations`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ report }) });
    setOpen(made.id); setReport("");
  }, "Investigation saved");
  const theme = () => { const d = document.documentElement.dataset; d.theme = d.theme === "light" ? "" : "light"; };
  const show = (id: number) => { setOpen(id); setPalette(false); setTimeout(() => document.getElementById(`i${id}`)?.scrollIntoView({ behavior: "smooth" }), 50); };

  return (
    <div className="flex min-h-screen">
      {side && (
        <nav aria-label="Projects" className="hidden w-60 shrink-0 border-r border-line bg-surface p-3 md:block">
          <p className="mb-6 flex items-center gap-2 px-2 text-base font-extrabold"><span className="h-3 w-3 rounded-full border-[3px] border-route" />Bug Localiser</p>
          <p className="mb-2 px-2 text-muted">Projects</p>
          {data?.projects.map((p) => (
            <div key={p.id} className="group flex items-center">
              <button onClick={() => setProject(p.id)} aria-current={current?.id === p.id} className={`min-w-0 flex-1 truncate border-l-4 px-2 py-2 text-left hover:bg-line ${current?.id === p.id ? "border-route bg-line" : "border-transparent"}`}>{p.name}</button>
              <button aria-label={`Delete ${p.name}`} className="p-2 opacity-40 hover:opacity-100" onClick={() => confirm(`Delete ${p.name} and its investigations?`) && run(() => api(`/projects/${p.id}`, { method: "DELETE" }), "Project deleted")}><Trash2 size={14} /></button>
            </div>
          ))}
          <button className={`${btn} mt-3 w-full`} disabled={busy} onClick={() => file.current?.click()}><FolderPlus size={15} />Add project ZIP</button>
        </nav>
      )}
      <input ref={file} type="file" accept=".zip" hidden onChange={(e) => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = ""; }} />
      <main className="min-w-0 flex-1">
        <header className="relative flex items-center gap-2 border-b border-line px-4 py-2">
          <button className={btn} aria-label="Toggle sidebar" onClick={() => setSide(!side)}><PanelLeft size={16} /></button>
          <button className={`${btn} mr-auto text-muted`} onClick={() => setPalette(true)}><Search size={15} />Search <kbd className="font-mono text-xs">⌘K</kbd></button>
          <span role="status" className="text-muted">{message}</span>
          <button className={btn} aria-label="Recent activity" aria-expanded={notes} onClick={() => setNotes(!notes)}><Bell size={16} /></button>
          <button className={btn} aria-label="Switch theme" onClick={theme}><SunMoon size={16} /></button>
          {notes && (
            <ul className="absolute right-4 top-14 z-10 w-80 rounded border border-line bg-surface p-3">
              {data?.investigations.slice(0, 5).map((i) => <li key={i.id} className="py-1">Investigation saved in {i.project}<br /><span className="text-muted">{when(i.created)}</span></li>)}
              {!data?.investigations.length && <li className="text-muted">Nothing yet.</li>}
            </ul>
          )}
        </header>
        {!data ? <div className="m-6 h-40 animate-pulse rounded bg-surface" aria-label="Loading" /> : !current ? (
          <section className="mx-auto max-w-xl px-6 py-24">
            <h1 className="text-4xl font-extrabold leading-tight">Follow a bug back to its source.</h1>
            <p className="my-4 text-muted">Add a Python project as a ZIP. It is stored on this computer and read, never run.</p>
            <button className="rounded bg-route px-5 py-3 font-extrabold text-ground" onClick={() => file.current?.click()}>Add your first project</button>
          </section>
        ) : (
          <div className="grid gap-8 p-6 lg:grid-cols-[minmax(0,1fr)_280px]">
            <div>
              <h1 className="text-2xl font-extrabold">{current.name}</h1>
              <p className="font-mono text-xs text-muted">{current.files} files · {current.functions} functions · {current.links} call links</p>
              <h2 className="mb-2 mt-6 font-extrabold">Checkup {findings && <span className="text-muted">· {findings.length} possible problems</span>}</h2>
              {!findings && <p className="animate-pulse text-muted">Checking the code…</p>}
              {findings?.length === 0 && <p className="text-muted">These checks found nothing. That does not prove the code is free of bugs.</p>}
              {findings?.map((f, n) => (
                <details key={`${id}-${n}`} className="mb-2 rounded border border-line bg-surface">
                  <summary className="cursor-pointer p-3 hover:bg-line">
                    <span className="font-semibold">{f.kind}</span> <span className="break-all font-mono text-xs text-muted">{f.path}:{f.line}</span>
                    <span className="block text-muted">{f.message}</span>
                  </summary>
                  <pre className="overflow-x-auto border-t border-line p-3 font-mono text-xs">{f.code}</pre>
                </details>
              ))}
              <h2 className="mt-8 font-extrabold">Investigate a specific bug</h2>
              <textarea aria-label="Error or description" value={report} onChange={(e) => setReport(e.target.value)} placeholder="Paste a traceback, or describe what went wrong" className="mt-4 h-28 w-full rounded border border-line bg-surface p-3 font-mono text-xs" />
              <button disabled={busy || report.trim().length < 10} onClick={investigate} className="rounded bg-route px-4 py-2 font-extrabold text-ground disabled:opacity-40">Investigate</button>
              <h2 className="mb-3 mt-8 font-extrabold">Investigations</h2>
              {!data.investigations.length && <p className="text-muted">Your saved investigations will appear here.</p>}
              <ol className="border-l-4 border-line">
                {data.investigations.map((i) => (
                  <li key={i.id} id={`i${i.id}`} className="relative pl-5">
                    <span className={`absolute -left-[9px] top-4 h-3.5 w-3.5 rounded-full border-[3px] bg-ground ${open === i.id ? "border-route" : "border-muted"}`} />
                    <button className="w-full py-3 text-left hover:bg-surface" aria-expanded={open === i.id} onClick={() => setOpen(open === i.id ? undefined : i.id)}>
                      <span className="block truncate font-semibold">{title(i)}</span><span className="text-muted">{i.project} · {when(i.created)}</span>
                    </button>
                    {open === i.id && !i.suspects.length && <p className="mb-2 text-muted">Nothing relevant found. This project may not have that feature, or try the names used in the code.</p>}
                    {open === i.id && i.suspects.slice(0, 5).map((s, n) => (
                      <div key={s.path + s.start} className="mb-2 rounded border border-line bg-surface p-3">
                        <p className="font-mono">{n + 1}. {s.name}() <span className="text-muted">{s.path}:{s.start}</span></p>
                        {s.reasons.map((r) => <p key={r} className="text-muted">{r}</p>)}
                      </div>
                    ))}
                  </li>
                ))}
              </ol>
            </div>
            <aside>
              <h2 className="mb-2 font-extrabold">Files that keep appearing</h2>
              {data.hotspots.map((h) => <p key={h.project + h.path} className="border-b border-line py-2"><span className="break-all font-mono text-xs">{h.path}</span><br /><span className="text-muted">top 3 suspect in {h.count} investigations · {h.project}</span></p>)}
              {!data.hotspots.length && <p className="text-muted">Shown once a file is suspected in two investigations.</p>}
              <a className="mt-6 block underline" href="/">Open the code viewer</a>
            </aside>
          </div>
        )}
      </main>
      <Command.Dialog open={palette} onOpenChange={setPalette} label="Command palette">
        <Command.Input placeholder="Search projects, investigations, actions" className="w-full border-b border-line bg-transparent p-4 outline-none" />
        <Command.List className="max-h-80 overflow-auto">
          <Command.Empty className="p-4 text-muted">No matches.</Command.Empty>
          <Command.Item onSelect={() => { setPalette(false); file.current?.click(); }}>Add project ZIP</Command.Item>
          <Command.Item onSelect={() => { theme(); setPalette(false); }}>Switch light or dark theme</Command.Item>
          {data?.projects.map((p) => <Command.Item key={p.id} value={`project ${p.name} ${p.id}`} onSelect={() => { setProject(p.id); setPalette(false); }}>Project: {p.name}</Command.Item>)}
          {data?.investigations.map((i) => <Command.Item key={i.id} value={`${title(i)} ${i.project} ${i.id}`} onSelect={() => show(i.id)}>{title(i)}</Command.Item>)}
        </Command.List>
      </Command.Dialog>
    </div>
  );
}
