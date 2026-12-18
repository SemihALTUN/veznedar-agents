export type Route = "data" | "contract" | "both" | "action" | "other_customer" | "out_of_scope";

export interface Source {
  id: number;
  bank: string;
  document: string;
  page: number;
  article: string | null;
}

export type ServerEvent =
  | { type: "thread"; thread_id: string }
  | { type: "step"; node: string; label: string; route?: Route }
  | { type: "token"; text: string }
  | { type: "approval"; thread_id: string; summary: string; action: string }
  | {
      type: "done";
      answer: string;
      route: Route | null;
      sql: string | null;
      columns: string[];
      rows: (string | number | null)[][];
      sources: Source[];
      latency_ms: number;
    }
  | { type: "error"; message: string };

export interface Step {
  node: string;
  label: string;
}

export interface Turn {
  id: number;
  question: string;
  route?: Route;
  steps: Step[];
  answer: string;
  status: "running" | "awaiting" | "done" | "error";
  approval?: { summary: string; action: string; decision?: "approved" | "rejected" };
  sql?: string | null;
  columns?: string[];
  rows?: (string | number | null)[][];
  sources?: Source[];
  latencyMs?: number;
  error?: string;
}
