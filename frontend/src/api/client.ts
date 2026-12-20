import type {
  ClaimStatus,
  ClusterDetail,
  ClusterSummary,
  DashboardStats,
  DemoScenario,
  MediaItem,
  ReportItem,
  VolunteerReview,
} from "../types";

export const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export function getDashboardStats(): Promise<DashboardStats> {
  return fetchJson<DashboardStats>("/dashboard/stats");
}

export function getClusters(params?: {
  status?: string;
  action_signal?: string;
  event_type?: string;
  data_origin?: string;
  search?: string;
}): Promise<ClusterSummary[]> {
  const qs = new URLSearchParams();
  if (params?.status) qs.set("status", params.status);
  if (params?.action_signal) qs.set("action_signal", params.action_signal);
  if (params?.event_type) qs.set("event_type", params.event_type);
  if (params?.data_origin) qs.set("data_origin", params.data_origin);
  if (params?.search) qs.set("search", params.search);
  const query = qs.toString() ? `?${qs.toString()}` : "";
  return fetchJson<ClusterSummary[]>(`/clusters${query}`);
}

export function getClusterDetail(id: number): Promise<ClusterDetail> {
  return fetchJson<ClusterDetail>(`/clusters/${id}`);
}

export function createReport(payload: {
  text: string;
  source_domain: string;
  account_handle: string;
  claimed_location?: string;
  lat?: number;
  lon?: number;
  witness_stamped?: boolean;
  witness_timestamp?: string;
  media_sha256?: string;
  data_origin?: "live" | "demo";
}): Promise<ReportItem> {
  return fetchJson<ReportItem>("/reports", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function uploadReportMedia(
  reportId: number,
  file: File,
  meta: {
    witness_stamped?: boolean;
    gps_lat?: number;
    gps_lon?: number;
    client_sha256?: string;
    captured_at?: string;
  }
): Promise<MediaItem> {
  const form = new FormData();
  form.append("file", file);
  form.append("witness_stamped", String(Boolean(meta.witness_stamped)));
  if (meta.gps_lat !== undefined) form.append("gps_lat", String(meta.gps_lat));
  if (meta.gps_lon !== undefined) form.append("gps_lon", String(meta.gps_lon));
  if (meta.client_sha256) form.append("client_sha256", meta.client_sha256);
  if (meta.captured_at) form.append("captured_at", meta.captured_at);

  const res = await fetch(`${API_BASE}/reports/${reportId}/media`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(`Upload failed (${res.status}): ${text}`);
  }
  return res.json() as Promise<MediaItem>;
}

export function getVolunteerQueue(): Promise<ClusterSummary[]> {
  return fetchJson<ClusterSummary[]>("/volunteer/queue");
}

export function submitVolunteerReview(payload: {
  cluster_id: number;
  reviewer_name: string;
  verdict: ClaimStatus;
  notes?: string;
}): Promise<VolunteerReview> {
  return fetchJson<VolunteerReview>("/volunteer/reviews", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getDemoScenario(): Promise<DemoScenario> {
  return fetchJson<DemoScenario>("/demo/scenario");
}

export function resetDemoData(): Promise<{ status: string }> {
  return fetchJson<{ status: string }>("/demo/reset", { method: "POST" });
}

export function shareCardUrl(clusterId: number, lang: "en" | "ta" | "hi"): string {
  return `${API_BASE}/cards/${clusterId}?lang=${lang}`;
}
