import { marked } from "marked";
import { markdown } from "../lib/data";

// Renders one of the exported Markdown documents at build time. The documents are this repo's own docs.
export default function Markdown({ file }: { file: string }) {
  const html = marked.parse(markdown(file), { async: false }) as string;
  return <article className="prose" dangerouslySetInnerHTML={{ __html: html }} />;
}
