"use client";
import { useEffect, useState } from "react";
import { api, Dna } from "../lib/api";

type Fn = { name: string; path: string; line: number };
type Map_ = { files: string[]; functions: Record<string, Fn>; links: [string, string][] };
const short = (p: string) => p.split("/").slice(-2).join("/");

export default function Architecture({ id, impact }: { id: number; impact: boolean }) {
  const [map, setMap] = useState<Map_>();
  const [dna, setDna] = useState<Dna>();
  const [pick, setPick] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    api<Map_>(`/projects/${id}/map`).then(setMap).catch((e) => setError(e.message));
    api<Dna>(`/projects/${id}/dna`).then(setDna).catch((e) => setError(e.message));
  }, [id]);
  if (error) return <p role="alert" className="text-route">{error}</p>;
  if (!map) return <p className="animate-pulse text-muted">Mapping the code…</p>;
  const fn = map.functions;
  const label = (n: string) => `${fn[n].name}()  ${short(fn[n].path)}:${fn[n].line}`;

  if (impact) {
    const reached = new Map<string, number>();
    let front = [pick];
    for (let step = 1; step <= 3 && pick; step++) {
      front = map.links.filter(([a, b]) => front.includes(b) && a !== pick && !reached.has(a)).map(([a]) => a);
      front.forEach((n) => reached.set(n, step));
    }
    const touched = [pick, ...reached.keys()].filter(Boolean);
    const routes = dna?.endpoints.filter((e) => touched.some((n) => fn[n].path === e.path && fn[n].line >= e.line && fn[n].line - e.line <= 3)) ?? [];
    return (
      <section>
        <label className="block text-muted">Which function are you about to change?
          <select value={pick} onChange={(e) => setPick(e.target.value)} className="mt-1 block w-full rounded border border-line bg-surface p-2 font-mono text-xs">
            <option value="">Choose a function</option>
            {Object.keys(fn).map((n) => <option key={n} value={n}>{label(n)}</option>)}
          </select>
        </label>
        {pick && <>
          <h2 className="mt-4 font-extrabold">{reached.size} functions could be affected</h2>
          {[...reached].map(([n, step]) => <p key={n} className="border-b border-line py-1 font-mono text-xs">{label(n)} <span className="text-muted">{step} step(s) away</span></p>)}
          <h2 className="mt-4 font-extrabold">API endpoints to retest</h2>
          {routes.map((e) => <p key={e.method + e.route} className="font-mono text-xs">{e.method} {e.route}</p>)}
          {!routes.length && <p className="text-muted">None traced.</p>}
          <p className="mt-3 text-muted">Read from the code, up to 3 steps. It can miss links.</p>
        </>}
      </section>
    );
  }

  const files = map.files.filter((f) => Object.values(fn).some((x) => x.path === f)).slice(0, 24);
  const at = (i: number) => [350 + 240 * Math.cos((2 * Math.PI * i) / files.length), 270 + 210 * Math.sin((2 * Math.PI * i) / files.length)];
  const edges = [...new Set(map.links.map(([a, b]) => `${fn[a].path}>${fn[b].path}`))].map((e) => e.split(">")).filter(([a, b]) => a !== b && files.includes(a) && files.includes(b));
  return (
    <section>
      <svg viewBox="0 0 700 540" className="w-full" aria-label="Which files call which">
        <defs><marker id="arrow" viewBox="0 0 8 8" refX="15" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="var(--m)" /></marker></defs>
        {edges.map(([a, b]) => {
          const [x1, y1] = at(files.indexOf(a)), [x2, y2] = at(files.indexOf(b));
          const on = pick === a || pick === b;
          return <line key={a + b} x1={x1} y1={y1} x2={x2} y2={y2} stroke={on ? "var(--r)" : "var(--m)"} strokeWidth={on ? 3 : 1} opacity={pick && !on ? 0.15 : 0.8} markerEnd="url(#arrow)" />;
        })}
        {files.map((f, i) => {
          const [x, y] = at(i);
          return (
            <g key={f} tabIndex={0} role="button" onClick={() => setPick(pick === f ? "" : f)} onKeyDown={(e) => e.key === "Enter" && setPick(f)} className="cursor-pointer">
              <circle cx={x} cy={y} r="9" fill="var(--s)" stroke={pick === f ? "var(--r)" : "var(--t)"} strokeWidth="4" />
              <text x={x} y={y - 16} textAnchor="middle" fontSize="12" fill="var(--t)">{short(f)}</text>
            </g>
          );
        })}
      </svg>
      <p className="text-muted">Arrows show which file calls which. Select a file to trace its connections.{map.files.length > 24 && " Showing up to 24 files."}</p>
      {Object.keys(fn).filter((n) => fn[n].path === pick).map((n) => <p key={n} className="font-mono text-xs">{label(n)}</p>)}
    </section>
  );
}
