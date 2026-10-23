import type { Metadata } from "next";
import Markdown from "../Markdown";

export const metadata: Metadata = { title: "Labeling guide · pub-benchmark" };

export default function Page() {
  return <Markdown file="labeling-guide.md" />;
}
