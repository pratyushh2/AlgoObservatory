export type ProcessInput = {
  pid: string;
  arrival_time: number;
  burst_time: number;
  priority?: number | null;
};

export type EdgeInput = {
  source: string;
  target: string;
  weight: number;
  directed?: boolean;
};

export type SchedulingSnapshot = {
  step: number;
  time: number;
  event_kind: string;
  event: string;
  running: string | null;
  ready_queue: string[];
  remaining: Record<string, number>;
  process_states: Record<string, string>;
  queue_levels: Record<string, number> | null;
  queue_contents: string[][] | null;
  level_change: { pid: string; from_level: number; to_level: number; reason: string } | null;
  quantum_used: number | null;
  preemptive: boolean | null;
};

export type RoutingSnapshot = {
  step: number;
  event_kind: string;
  event: string;
  distances: Record<string, number | null> | null;
  previous: Record<string, string | null> | null;
  current_node: string | null;
  frontier: { node: string; distance: number | null }[] | null;
  visited: string[] | null;
  relaxed_edge: {
    u: string;
    v: string;
    old_distance: number | null;
    new_distance: number;
    via: string | null;
  } | null;
  round: number | null;
  tables: Record<string, { dest: string; cost: number | null; next_hop: string | null }[]> | null;
  updates: Record<string, unknown>[] | null;
  converged: boolean | null;
};

export type SimulationRun = {
  algorithm: string;
  snapshots: (SchedulingSnapshot | RoutingSnapshot)[];
  summary: Record<string, unknown>;
  gantt?: { pid: string; start: number; end: number }[];
};

export type Example = { id: string; title: string; config: Record<string, unknown> };
export type ApiError = { error: string; message: string; details?: string[] | null };

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const error = body as Partial<ApiError> | null;
    throw new Error(error?.message ?? `Request failed with status ${response.status}`);
  }
  return body as T;
}

const post = <T>(path: string, body: unknown) =>
  request<T>(path, { method: "POST", body: JSON.stringify(body) });

export const api = {
  health: () => request<{ status: string }>("/health"),
  examples: (algorithm: string) => request<{ algorithm: string; examples: Example[] }>(`/examples/${algorithm}`),
  roundRobin: (body: { processes: ProcessInput[]; time_quantum: number }) => post<SimulationRun>("/simulate/scheduling/round-robin", body),
  mlfq: (body: { processes: ProcessInput[]; quantums: number[]; aging_threshold?: number | null; boost_rule?: string }) => post<SimulationRun>("/simulate/scheduling/mlfq", body),
  priority: (body: { processes: ProcessInput[]; preemptive: boolean }) => post<SimulationRun>("/simulate/scheduling/priority", body),
  dijkstra: (body: { nodes: string[]; edges: EdgeInput[]; source: string }) => post<SimulationRun>("/simulate/routing/dijkstra", body),
  distanceVector: (body: { nodes: string[]; edges: EdgeInput[]; max_rounds?: number }) => post<SimulationRun>("/simulate/routing/distance-vector", body),
  explain: (body: Record<string, unknown>) => post<Record<string, unknown>>("/explain", body),
};
