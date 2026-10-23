import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { items, type Item } from "../../../lib/data";

export function generateStaticParams() {
  return items().map((i) => ({ id: i.id }));
}

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  return { title: `${id} · pub-benchmark` };
}

const METHOD: Record<string, string> = {
  construction: "by construction: code proved the anchor terms absent from the parts shown",
  jury: "by the jury: both jurors agreed",
  human_adjudicated: "by a person deciding a jury split",
  pending: "not labeled yet",
};

function author(i: Item): string {
  if (!i.note) return "";
  if (i.note.author === "construction") return "written by the construction check (code)";
  if (i.note.author === "jury") return `model-written: the rationale of juror ${i.note.model_id}`;
  return "written by a person";
}

export default async function ItemPage({ params }: Props) {
  const { id } = await params;
  const i = items().find((x) => x.id === id);
  if (!i) notFound();
  return (
    <>
      <p className="small"><Link href="/items/">Items</Link> / {i.id}</p>
      <h1>{i.question}</h1>
      <dl className="meta">
        <dt>Document</dt>
        <dd><a href={i.document.url} rel="noopener">{i.document.title}</a></dd>
        <dt>Parts shown</dt>
        <dd>{i.document.parts.map((p) => `${p.heading} (${p.chars.toLocaleString("en-US")} characters)`).join("; ")}</dd>
        <dt>Label</dt>
        <dd>
          <strong>{i.label}</strong>{i.kind ? ` · ${i.kind.replace(/_/g, " ")}` : ""} · {METHOD[i.label_method] ?? i.label_method}
          {i.state_reason && <div className="small">{i.state}: {i.state_reason}</div>}
        </dd>
        <dt>Question by</dt>
        <dd>{i.question_author.kind === "model" ? `model ${i.question_author.id}` : i.question_author.id} · source: {i.source}</dd>
        {i.pair && <><dt>Pair</dt><dd>The same question asked of another version: <Link href={`/items/${i.pair}/`}>{i.pair}</Link></dd></>}
      </dl>

      {i.evidence.length > 0 && (
        <>
          <h2>Evidence</h2>
          <p className="small">The sentences that answer the question, quoted exactly from the document.</p>
          {i.evidence.map((e, n) => <blockquote className="span" key={n}>{e.text}</blockquote>)}
          {i.gold_answers.length > 0 && <p className="small">Short answers: {i.gold_answers.join(" / ")}</p>}
        </>
      )}

      {i.note && (
        <>
          <h2>Why</h2>
          <p>{i.note.text}</p>
          <p className="small">Note {author(i)}.</p>
        </>
      )}

      {i.construction && (
        <>
          <h2>How it was constructed</h2>
          <p className="small">The previous version of this document contained this passage; this version doesn&rsquo;t.
            The anchor terms below, and their variants, appear in it and nowhere in the parts shown: {i.construction.anchors.join(", ")}.</p>
          <blockquote className="span">{i.construction.source_text}</blockquote>
        </>
      )}

      {i.jurors.length > 0 && (
        <>
          <h2>Jury</h2>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Juror (served model)</th><th>Verdict</th><th>Rationale (model-written)</th></tr></thead>
              <tbody>
                {i.jurors.map((j) => <tr key={j.model}><td>{j.model}</td><td>{j.state.replace("_", " ")}</td><td>{j.rationale}</td></tr>)}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}
