"use client";
import { useEffect, useRef, useState } from "react";

export default function Settings({ show, onClose, onTheme }: { show: boolean; onClose: () => void; onTheme: () => void }) {
  const box = useRef<HTMLDialogElement>(null);
  const [size, setSize] = useState("13");
  const [wrap, setWrap] = useState(false);
  useEffect(() => {
    if (!show) return box.current?.close();
    setSize(localStorage.getItem("fontSize") ?? "13");
    setWrap(localStorage.getItem("wrap") === "on");
    box.current?.showModal();
  }, [show]);
  return (
    <dialog ref={box} onClose={onClose} aria-labelledby="settings-title" className="m-auto w-[min(420px,92vw)] rounded border border-line bg-surface p-6 backdrop:bg-black/60" style={{ color: "var(--t)" }}>
      <h2 id="settings-title" className="mb-4 text-xl font-extrabold">Settings</h2>
      <button onClick={onTheme} className="mb-4 rounded border border-line px-3 py-2 hover:bg-line">Switch light or dark theme</button>
      <label className="mb-3 block">Code font size
        <select value={size} onChange={(e) => { setSize(e.target.value); localStorage.setItem("fontSize", e.target.value); }} className="ml-3 rounded border border-line bg-surface p-1">
          {["12", "13", "15", "17"].map((s) => <option key={s}>{s}</option>)}
        </select>
      </label>
      <label className="mb-4 flex items-center gap-2">
        <input type="checkbox" checked={wrap} onChange={(e) => { setWrap(e.target.checked); localStorage.setItem("wrap", e.target.checked ? "on" : "off"); }} />Wrap long lines in code
      </label>
      <p className="mb-4 text-muted">Code settings apply the next time you open the Code tab.</p>
      <button onClick={onClose} className="rounded bg-route px-4 py-2 font-extrabold text-ground">Done</button>
    </dialog>
  );
}
