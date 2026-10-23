import type { Metadata } from "next";
import Markdown from "../Markdown";

export const metadata: Metadata = { title: "Methodology · pub-benchmark" };

export default function Page() {
  return <Markdown file="methodology.md" />;
}
