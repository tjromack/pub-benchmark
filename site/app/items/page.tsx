import type { Metadata } from "next";
import { items } from "../../lib/data";
import ItemTable from "./ItemTable";

export const metadata: Metadata = { title: "Items · pub-benchmark" };

export default function Items() {
  const rows = items().map(({ id, domain, label, source, question, state }) => ({ id, domain, label, source, question, state }));
  return (
    <>
      <h1>Items</h1>
      <p className="lede">
        Every item is one question asked of one public document. &ldquo;Not answerable&rdquo; means the parts shown
        don&rsquo;t state the answer, not that it&rsquo;s unknowable. &ldquo;Pending&rdquo; items wait for the jury;
        contested and excluded items are kept with their reasons and never scored.
      </p>
      <ItemTable rows={rows} />
    </>
  );
}
