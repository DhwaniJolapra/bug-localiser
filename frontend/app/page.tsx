"use client";
import { Command } from "cmdk";
import { Bell, FolderPlus, GitBranch, PanelLeft, Search, SunMoon, Trash2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import Architecture from "./architecture";
import Assistant from "./assistant";
import Settings from "./settings";
import Actions from "./actions";
import Guide, { Tour } from "./guide";
import Studio from "./studio";
import Overview from "./overview";
import { api, Investigation, Summary } from "../lib/api";

const when = (s: string) => new Date(s.replace(" ", "T") + "Z").toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
const title = (i: Investigation) => i.report.trim().split("\n").pop()!.slice(0, 90);
const GROUPS: Record<string, string[]> = { Project: ["Overview", "Architecture"], "Action centre": ["Action centre"], Code: ["Code", "Investigate", "Impact"], Assistant: ["Assistant"] };
const LABEL: Record<string, string> = { Code: "Editor", Investigate: "Find a bug", Impact: "Change impact" };
const TABS = Object.values(GROUPS).flat();
const btn = "flex items-center gap-2 rounded border border-line px-3 py-2 hover:bg-line";

export default function Home() {
  const [data, setData] = useState<Summary>();
  const [tab, setTab] = useState("Overview");
  const [target, setTarget] = useState<{ path: string; line: number }>();
  const [tour, setTour] = useState(false);
  useEffect(() => { if (!localStorage.getItem("toured")) setTour(true); }, []);
  const endTour = () => { localStorage.setItem("toured", "1"); setTour(false); };
  const [settings, setSettings] = useState(false);
  useEffect(() => { document.documentElement.dataset.theme = localStorage.getItem("theme") ?? ""; }, []);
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
  const importRepo = () => {
    const url = prompt("Paste a public GitHub repository link");
    if (url) run(async () => {
      const made = await api<{ id: number }>("/projects/github", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url }) });
      setProject(made.id);
      setTarget(undefined);
    }, "Project imported");
  };
  const current = data?.projects.find((p) => p.id === project) ?? data?.projects[0];
  const investigate = () => current && run(async () => {
    const made = await api<{ id: number }>(`/projects/${current.id}/investigations`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ report }) });
    setOpen(made.id); setReport("");
  }, "Investigation saved");
  const theme = () => { const d = document.documentElement.dataset; d.theme = d.theme === "light" ? "" : "light"; localStorage.setItem("theme", d.theme); };
  const show = (id: number) => { setTab("Investigate"); setOpen(id); setPalette(false); setTimeout(() => document.getElementById(`i${id}`)?.scrollIntoView({ behavior: "smooth" }), 50); };

  return (
    <div className="flex min-h-screen">
      {side && (
        <nav aria-label="Projects" className="hidden w-60 shrink-0 border-r border-line bg-surface p-3 md:block">
          <p className="mb-6 flex items-center gap-2 px-2 text-base font-extrabold"><span className="h-3 w-3 rounded-full border-[3px] border-route" />Bug Localiser</p>
          <p className="mb-2 px-2 text-muted">Projects</p>
          {data?.projects.map((p) => (
            <div key={p.id} className="group flex items-center">
              <button onClick={() => { setProject(p.id); setTarget(undefined); }} aria-current={current?.id === p.id} className={`min-w-0 flex-1 truncate border-l-4 px-2 py-2 text-left hover:bg-line ${current?.id === p.id ? "border-route bg-line" : "border-transparent"}`}>{p.name}</button>
              <button aria-label={`Delete ${p.name}`} className="p-2 opacity-40 hover:opacity-100" onClick={() => confirm(`Delete ${p.name} and its investigations?`) && run(() => api(`/projects/${p.id}`, { method: "DELETE" }), "Project deleted")}><Trash2 size={14} /></button>
            </div>
          ))}
          <button className={`${btn} mt-3 w-full`} disabled={busy} onClick={() => file.current?.click()}><FolderPlus size={15} />Add project ZIP</button>
          <button className={`${btn} mt-2 w-full`} disabled={busy} onClick={importRepo}><GitBranch size={15} />Import from GitHub</button>
        </nav>
      )}
      <input ref={file} type="file" accept=".zip" hidden onChange={(e) => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = ""; }} />
      <main className="min-w-0 flex-1">
        <header className="relative flex items-center gap-2 border-b border-line px-4 py-2">
          <button className={btn} aria-label="Toggle sidebar" onClick={() => setSide(!side)}><PanelLeft size={16} /></button>
          <button className={`${btn} mr-auto text-muted`} onClick={() => setPalette(true)}><Search size={15} />Search <kbd className="font-mono text-xs">⌘K</kbd></button>
          <span role="status" className="text-muted">{message}</span>
          <button className={btn} aria-label="Recent activity" aria-expanded={notes} onClick={() => setNotes(!notes)}><Bell size={16} /></button>
          <button className={btn} onClick={() => setTour(true)}>How it works</button>
          <button className={btn} onClick={() => setSettings(true)}>Settings</button>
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
            <button className="ml-3 underline" onClick={importRepo}>or import from GitHub</button>
          </section>
        ) : (
          <div className="grid gap-8 p-6 lg:grid-cols-[minmax(0,1fr)_280px]">
            <div>
              <h1 className="text-2xl font-extrabold">{current.name}</h1>
              <p className="font-mono text-xs text-muted">{current.files} files · {current.functions} functions · {current.links} call links</p>
              <div role="tablist" className="my-5 flex gap-1 border-b border-line">
                {Object.entries(GROUPS).map(([group, views]) => (
                  <button key={group} role="tab" aria-selected={views.includes(tab)} onClick={() => setTab(views[0])} className={`border-b-4 px-4 py-2 text-base font-extrabold ${views.includes(tab) ? "border-route" : "border-transparent text-muted hover:bg-line"}`}>{group}</button>
                ))}
              </div>
              {Object.values(GROUPS).filter((views) => views.length > 1 && views.includes(tab)).map((views) => (
                <div key={views[0]} className="mb-4 flex gap-2">
                  {views.map((view) => <button key={view} aria-pressed={tab === view} onClick={() => setTab(view)} className={`rounded border px-3 py-1 ${tab === view ? "border-route" : "border-line text-muted"}`}>{LABEL[view] ?? view}</button>)}
                </div>
              ))}
              <Guide id={current.id} tab={tab} onTab={setTab} onOpen={(path, line) => { setTarget({ path, line }); setTab("Code"); }} />
              {tab === "Action centre" && <Actions key={`x${current.id}`} id={current.id} name={current.name} onUpdated={load} onOpen={(path, line) => { setTarget({ path, line }); setTab("Code"); }} />}
              {tab === "Overview" && <Overview key={current.id} id={current.id} onFindings={() => setTab("Action centre")} />}
              {(tab === "Architecture" || tab === "Impact") && <Architecture key={`${tab}${current.id}`} id={current.id} impact={tab === "Impact"} />}
              {tab === "Code" && <Studio key={`c${current.id}`} id={current.id} target={target} />}
              {tab === "Assistant" && <Assistant key={`a${current.id}`} id={current.id} onOpen={(path, line) => { setTarget({ path, line }); setTab("Code"); }} />}
              {tab === "Investigate" && <>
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
              </>}
            </div>
            <aside>
              <h2 className="mb-2 font-extrabold">Files that keep appearing</h2>
              {data.hotspots.map((h) => <p key={h.project + h.path} className="border-b border-line py-2"><span className="break-all font-mono text-xs">{h.path}</span><br /><span className="text-muted">top 3 suspect in {h.count} investigations · {h.project}</span></p>)}
              {!data.hotspots.length && <p className="text-muted">Shown once a file is suspected in two investigations.</p>}
              <a className="mt-6 block underline" href="/">About Bug Localiser</a>
            </aside>
          </div>
        )}
      </main>
      <Tour show={tour} onClose={endTour} />
      <Settings show={settings} onClose={() => setSettings(false)} onTheme={theme} />
      <Command.Dialog open={palette} onOpenChange={setPalette} label="Command palette">
        <Command.Input placeholder="Search projects, investigations, actions" className="w-full border-b border-line bg-transparent p-4 outline-none" />
        <Command.List className="max-h-80 overflow-auto">
          <Command.Empty className="p-4 text-muted">No matches.</Command.Empty>
          <Command.Item onSelect={() => { setPalette(false); file.current?.click(); }}>Add project ZIP</Command.Item>
          {TABS.map((name) => <Command.Item key={name} onSelect={() => { setTab(name); setPalette(false); }}>Go to {name}</Command.Item>)}
          <Command.Item onSelect={() => { setPalette(false); importRepo(); }}>Import from GitHub</Command.Item>
          <Command.Item onSelect={() => { setPalette(false); setTour(true); }}>Show the welcome tour</Command.Item>
          <Command.Item onSelect={() => { setPalette(false); setSettings(true); }}>Settings</Command.Item>
          <Command.Item onSelect={() => { theme(); setPalette(false); }}>Switch light or dark theme</Command.Item>
          {data?.projects.map((p) => <Command.Item key={p.id} value={`project ${p.name} ${p.id}`} onSelect={() => { setProject(p.id); setPalette(false); }}>Project: {p.name}</Command.Item>)}
          {data?.investigations.map((i) => <Command.Item key={i.id} value={`${title(i)} ${i.project} ${i.id}`} onSelect={() => show(i.id)}>{title(i)}</Command.Item>)}
        </Command.List>
      </Command.Dialog>
    </div>
  );
}
