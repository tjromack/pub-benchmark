"use client";
import Link from "next/link";
import { useState } from "react";

export type Row = { id: string; domain: string; label: string; source: string; question: string; state: string };

const chip = (label: string) =>
  label === "answerable" ? "chip answerable" : label === "not answerable" ? "chip unanswerable" : "chip pending";

// Filtering only: the rows arrive from items.json, and nothing is computed from them.
export default function ItemTable({ rows }: { rows: Row[] }) {
  const [domain, setDomain] = useState("all");
  const [label, setLabel] = useState("all");
  const [source, setSource] = useState("all");
  const [q, setQ] = useState("");
  const opts = (k: keyof Row) => Array.from(new Set(rows.map((r) => r[k]))).sort();
  const shown = rows.filter((r) =>
    (domain === "all" || r.domain === domain) && (label === "all" || r.label === label) &&
    (source === "all" || r.source === source) && (!q || r.question.toLowerCase().includes(q.toLowerCase())));
  const select = (value: string, set: (v: string) => void, k: keyof Row, name: string) => (
    <label className="small">
      {name}{" "}
      <select value={value} onChange={(e) => set(e.target.value)}>
        <option value="all">all</option>
        {opts(k).map((o) => <option key={o} value={o}>{o}</option>)}
      </select>
    </label>
  );
  return (
    <>
      <div className="filters">
        {select(domain, setDomain, "domain", "Domain")}
        {select(label, setLabel, "label", "Label")}
        {select(source, setSource, "source", "Source")}
        <label className="small">Search <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="question text" /></label>
        <span className="small">{shown.length} of {rows.length}</span>
      </div>
      <div className="table-wrap">
        <table>
          <thead><tr><th>Item</th><th>Label</th><th>Question</th><th>Source</th></tr></thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.id}>
                <td className="num"><Link href={`/items/${r.id}/`}>{r.id}</Link></td>
                <td><span className={chip(r.label)}>{r.label}</span></td>
                <td>{r.question}</td>
                <td className="small">{r.source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
