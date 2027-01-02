"use client";
import { useEffect, useRef, useState } from "react";
import { api, Finding } from "../lib/api";

const ABOUT: Record<string, string> = {
  Overview: "What your project is made of. Open a list to see the details.",
  Findings: "Possible problems. Open one to read it, then mark it fixed or ignored.",
  Code: "Read your files. Pick one on the left; press ⌘F to search inside it.",
  Architecture: "Which files call which. Click a circle to trace its connections.",
  Impact: "Choose a function before you change it, to see what else could be affected.",
  Changes: "Upload a newer ZIP to see which problems are no longer found.",
  Docs: "A README draft. Fill in the TODO lines, then download it.",
  Report: "Where this project stands, what to fix first and whether it is improving.",
  Board: "Track problems from new to fixed. Add them from Report, or type your own.",
  Investigate: "Paste an error or describe a bug to get functions to check first.",
  Assistant: "Ask about this project. Check the linked code, because answers can be wrong.",
};
const NEXT: Record<string, [string, string]> = {
  Overview: ["See how the files connect", "Architecture"],
  Findings: ["See how the files connect", "Architecture"],
  Code: ["Check what a change here could affect", "Impact"],
  Architecture: ["Pick a function and check its impact", "Impact"],
  Impact: ["Made your change? Compare the new version", "Changes"],
  Changes: ["Update your README", "Docs"],
  Docs: ["Get a report to share", "Report"],
  Report: ["Fix something, then compare versions", "Changes"],
  Board: ["Fixed something? Compare the new version", "Changes"],
  Investigate: ["Read the suspect code", "Code"],
  Assistant: ["Chasing a specific bug? Investigate it", "Investigate"],
};

export default function Guide({ id, tab, onTab, onOpen }: { id: number; tab: string; onTab: (t: string) => void; onOpen: (path: string, line: number) => void }) {
  const [open, setOpen] = useState<Finding[]>([]);
  useEffect(() => {
    api<{ findings: Finding[] }>(`/projects/${id}/findings`).then((r) => setOpen(r.findings.filter((f) => f.status === "open"))).catch(() => setOpen([]));
  }, [id, tab]);
  let [text, target] = NEXT[tab];
  let act = () => onTab(target);
  if (tab === "Overview" && open.length) { text = `Review ${open.length} possible problems`; act = () => onTab("Findings"); }
  if (tab === "Findings" && open.length) { text = "Open the first one in the code"; act = () => onOpen(open[0].path, open[0].line); }

  return (
    <div className="no-print mb-4 flex flex-wrap items-center gap-3 text-muted">
      <p className="flex-1">{ABOUT[tab]}</p>
      <button onClick={act} className="border-l-4 border-route bg-surface px-3 py-2 text-left font-semibold hover:bg-line">
        <span className="block text-xs font-normal text-muted">What next?</span>
        <span style={{ color: "var(--t)" }}>{text} →</span>
      </button>
    </div>
  );
}

const STEPS = [
  ["Add a project", "Upload a ZIP or import a public GitHub link from the left side. Your code is read, never run."],
  ["Look around", "Overview shows what it contains. Architecture shows how the files connect."],
  ["Find problems", "Findings lists possible issues. Each one opens at its line. Investigate traces a bug you describe."],
  ["Fix and compare", "Change your code, upload it under Changes, and see what is no longer found. ⌘K jumps anywhere."],
];

export function Tour({ show, onClose }: { show: boolean; onClose: () => void }) {
  const [step, setStep] = useState(0);
  const box = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (show) { setStep(0); box.current?.showModal(); } else box.current?.close();
  }, [show]);
  const button = "rounded border border-line px-4 py-2 hover:bg-line";
  return (
    <dialog ref={box} onClose={onClose} aria-labelledby="tour-title" className="m-auto w-[min(480px,92vw)] rounded border border-line bg-surface p-6 backdrop:bg-black/60" style={{ color: "var(--t)" }}>
      <p className="text-muted">Step {step + 1} of {STEPS.length}</p>
      <h2 id="tour-title" className="mt-1 text-2xl font-extrabold">{STEPS[step][0]}</h2>
      <p className="my-4 min-h-16">{STEPS[step][1]}</p>
      <div className="flex gap-2">
        <button className={`${button} mr-auto`} onClick={onClose}>Skip</button>
        {step > 0 && <button className={button} onClick={() => setStep(step - 1)}>Back</button>}
        <button className="rounded bg-route px-4 py-2 font-extrabold text-ground" onClick={() => (step < STEPS.length - 1 ? setStep(step + 1) : onClose())}>
          {step < STEPS.length - 1 ? "Next" : "Start"}
        </button>
      </div>
    </dialog>
  );
}
