// The only way the site gets data: the files tools/export_site.py writes (pin 1). Every value arrives formatted;
// nothing here or in any page computes a number. SITE_DATA=data-dev points a local build at the dev-only export.
import { readFileSync } from "node:fs";
import path from "node:path";

const DIR = path.join(process.cwd(), process.env.SITE_DATA ?? "data");

function json<T>(name: string): T {
  return JSON.parse(readFileSync(path.join(DIR, name), "utf-8")) as T;
}

export function markdown(name: string): string {
  return readFileSync(path.join(DIR, name), "utf-8");
}

export type Actor = { kind: "model" | "human"; id: string };

export type Item = {
  id: string;
  domain: string;
  state: string;
  state_reason: string | null;
  label: string;
  kind: string | null;
  source: string;
  label_method: string;
  question: string;
  question_author: Actor;
  document: { title: string; url: string; version: string; parts: { heading: string; chars: number }[] };
  evidence: { part: string; text: string }[];
  gold_answers: string[];
  note: { text: string; author: string; model_written: boolean; model_id: string | null } | null;
  jurors: { model: string; state: string; rationale: string }[];
  construction: { anchors: string[]; source_text: string } | null;
  pair: string | null;
};

export type Cell = { value: string; interval?: string; detail: string };

export type Run = {
  run: string;
  model: string;
  date: string;
  mode: string;
  prompt: string;
  items: number;
  dev: boolean;
  metrics: Record<string, Cell>;
  cost_per_100: string;
  latency: string;
  flags: string[];
  breakdowns: { cell: string; items: number; small: boolean; metrics: Record<string, Cell> }[];
};

export type Version = { version: string; key: string; date: string };

export type Results = {
  published: Run[];
  dev: Run[];
  version: Version | null;
  prior_versions: Version[];
  metrics: { id: string; name: string }[];
  intervals: string;
  small_cell: number;
  missing_providers: string[];
};

export type Summary = {
  title: string;
  promise: string;
  key_status: string;
  domains: { id: string; coverage: string; items: number; states: Record<string, number>; labels: Record<string, number> }[];
};

export const items = (): Item[] => json<Item[]>("items.json");
export const results = (): Results => json<Results>("results.json");
export const summary = (): Summary => json<Summary>("summary.json");
