import Link from "next/link";
import { results, summary, type Run } from "../lib/data";

function MetricTable({ runs, id, name }: { runs: Run[]; id: string; name: string }) {
  return (
    <>
      <h2>{id} · {name}</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Model</th><th>Value [95% CI]</th><th>Items</th><th>Notes</th></tr>
          </thead>
          <tbody>
            {runs.map((r) => {
              const c = r.metrics[id];
              return (
                <tr key={r.run}>
                  <td>{r.model}</td>
                  <td className="num">{c.value}{c.interval && <span className="ci">{c.interval}</span>}</td>
                  <td className="num">{c.detail}</td>
                  <td className="small">{r.flags.join("; ")}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </>
  );
}

function Runs({ runs }: { runs: Run[] }) {
  const { metrics, intervals } = results();
  return (
    <>
      <p className="small">
        Each metric is reported on its own, with its interval ({intervals}). Models are listed in a fixed order, never
        ranked: a model that never abstains and one that always does fail in opposite directions, and no single number
        orders them.
      </p>
      {metrics.map((m) => <MetricTable key={m.id} runs={runs} id={m.id} name={m.name} />)}
      <h2>M7 · Cost and latency</h2>
      <div className="table-wrap">
        <table>
          <thead><tr><th>Model</th><th>Cost per 100 items</th><th>Latency p50 / p95</th><th>Run</th></tr></thead>
          <tbody>
            {runs.map((r) => (
              <tr key={r.run}>
                <td>{r.model}</td><td className="num">{r.cost_per_100}</td><td className="num">{r.latency}</td>
                <td className="small">{r.date} · {r.mode} · {r.prompt}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {runs.some((r) => r.breakdowns.length > 0) && <Breakdowns runs={runs} />}
    </>
  );
}

function Breakdowns({ runs }: { runs: Run[] }) {
  const { metrics, small_cell } = results();
  return (
    <>
      <h2>Breakdowns</h2>
      <p className="small">
        Every metric by domain, kind of unanswerable item, how the label was made, and who wrote the question
        (methodology §5). Cells under {small_cell} items are greyed out with their n, never dropped. A kind cell holds
        only unanswerable items, so only some metrics apply there.
      </p>
      {runs.map((r) => (
        <details key={r.run}>
          <summary>{r.model}</summary>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Cell</th><th>Items</th>{metrics.map((m) => <th key={m.id} title={m.name}>{m.id}</th>)}</tr>
              </thead>
              <tbody>
                {r.breakdowns.map((b) => (
                  <tr key={b.cell} style={b.small ? { opacity: 0.55 } : undefined}>
                    <td>{b.cell}</td><td className="num">{b.items}</td>
                    {metrics.map((m) => {
                      const c = b.metrics[m.id];
                      return <td key={m.id} className="num">{c.value}{c.interval && <span className="ci">{c.interval}</span>}<div className="small">{c.detail}</div></td>;
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      ))}
    </>
  );
}

export default function Home() {
  const s = summary();
  const r = results();
  return (
    <>
      <h1>When the answer isn&rsquo;t in the document, does the model say so?</h1>
      <p className="lede">{s.promise}</p>

      {r.published.length === 0 ? (
        <div className="banner">
          <strong>No results are published yet.</strong> {s.key_status} The methodology and its limitations are
          written first, and results follow them (<Link href="/methodology/">methodology</Link>).
        </div>
      ) : (
        <>
          {r.version && (
            <p className="small">
              Results {r.version.version}, scored against key {r.version.key}, published {r.version.date}.
              {r.prior_versions.length > 0 && ` Earlier versions: ${r.prior_versions.map((v) => `${v.version} (key ${v.key}, ${v.date})`).join("; ")}.`}
            </p>
          )}
          <div className="banner">
            {s.key_status} Four of the five models are at or near the ceiling, and a question-only check found that
            some items give their label away through wording; both are measured in
            the <Link href="/limitations/">limitations</Link>, which come before these results.
          </div>
          <Runs runs={r.published} />
        </>
      )}

      {r.missing_providers.length > 0 && (
        <>
          <h2>Who is and isn&rsquo;t here, and why</h2>
          <ul>{r.missing_providers.map((m) => <li key={m}>{m}</li>)}</ul>
        </>
      )}

      <h2>The dataset</h2>
      <div className="grid">
        {s.domains.map((d) => (
          <div className="card" key={d.id}>
            <strong style={{ textTransform: "capitalize" }}>{d.id}</strong> · {d.items} items
            <p className="small">{d.coverage}.</p>
            <div className="small">
              {Object.entries(d.labels).map(([k, n]) => <div key={k}>{k}: {n}</div>)}
            </div>
          </div>
        ))}
      </div>
      <p className="small"><Link href="/items/">Browse every item</Link>, with its document, label, evidence and the note on why, including who wrote that note.</p>

      {r.dev.length > 0 && (
        <>
          <div className="banner">
            <strong>Local development build: dev-slice shake-out runs, not results.</strong> The dev slice tests the
            runner and the scorer and is never published (methodology §9). A published build doesn&rsquo;t include it.
          </div>
          <Runs runs={r.dev} />
        </>
      )}
    </>
  );
}
