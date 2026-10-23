import type { Metadata } from "next";
import Markdown from "../Markdown";

export const metadata: Metadata = { title: "Limitations · pub-benchmark" };

export default function Page() {
  return <Markdown file="limitations.md" />;
}
