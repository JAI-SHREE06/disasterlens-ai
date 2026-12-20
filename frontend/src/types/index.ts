export type ClaimStatus = "Corroborated" | "Unverified" | "Conflicting" | "Outdated";
export type ActionSignal = "Act Now" | "Verify First" | "Don't Forward";
export type DataOrigin = "live" | "demo";

export interface MediaItem {
  id: number;
  report_id: number;
  file_path: string;
  media_type: string;
  sha256_hash: string;
  phash: string | null;
  ocr_text: string | null;
  dejavu_match_id: string | null;
  dejavu_similarity: number | null;
  dejavu_status: string;
  witness_stamped: boolean;
  gps_lat: number | null;
  gps_lon: number | null;
  captured_at: string | null;
  created_at: string;
}

export interface VolunteerReview {
  id: number;
  cluster_id: number;
  claim_atom_id: number | null;
  reviewer_name: string;
  verdict: ClaimStatus;
  notes: string | null;
  created_at: string;
}

export interface ClusterSummary {
  id: number;
  title: string;
  dna_fingerprint: string;
  event_type: string;
  status: ClaimStatus;
  action_signal: ActionSignal;
  credibility_score: number | null;
  score_breakdown_json: Record<string, number | string | Record<string, number>>;
  explanation: string;
  what_would_change: string;
  primary_lat: number | null;
  primary_lon: number | null;
  data_origin: DataOrigin;
  total_reports: number;
  independent_sources: number;
  echo_copies: number;
  updated_at: string;
}

export interface ReportItem {
  id: number;
  cluster_id: number | null;
  text: string;
  language: string;
  dna_fingerprint: string | null;
  source_domain: string;
  account_handle: string;
  claimed_location: string | null;
  lat: number | null;
  lon: number | null;
  witness_stamped: boolean;
  witness_timestamp: string | null;
  media_sha256: string | null;
  is_echo_copy: boolean;
  data_origin: DataOrigin;
  created_at: string;
}

export interface ClaimAtom {
  id: number;
  report_id: number;
  cluster_id: number | null;
  event_type: string;
  place: string | null;
  time_ref: string | null;
  severity: string | null;
  need: string | null;
  status: ClaimStatus;
  evidence_summary: string | null;
  is_stale: boolean;
  expires_at: string | null;
  created_at: string;
}

export interface EvidenceCheck {
  id: number;
  cluster_id: number;
  check_type: string;
  result: string;
  summary: string;
  details_json: Record<string, unknown>;
  data_origin: DataOrigin;
  checked_at: string;
}

export interface TimelineEvent {
  id: number;
  claim_atom_id: number | null;
  cluster_id: number;
  event_type: string;
  description: string;
  previous_status: string | null;
  new_status: string | null;
  created_at: string;
}

export interface ClusterDetail extends ClusterSummary {
  reports: ReportItem[];
  claim_atoms: ClaimAtom[];
  evidence_checks: EvidenceCheck[];
  timeline_events: TimelineEvent[];
  media_items: MediaItem[];
  volunteer_reviews: VolunteerReview[];
}

export interface DashboardStats {
  total_clusters: number;
  total_reports: number;
  echo_copies_collapsed: number;
  by_status: Record<ClaimStatus, number>;
  by_action_signal: Record<ActionSignal, number>;
  by_data_origin: Record<DataOrigin, number>;
  volunteer_queue_count: number;
}

export interface DemoStep {
  label: string;
  payload: {
    text: string;
    source_domain: string;
    account_handle: string;
    claimed_location?: string;
    lat?: number;
    lon?: number;
    witness_stamped?: boolean;
    data_origin?: DataOrigin;
  };
}

export interface DemoScenario {
  scenario: string;
  data_origin: DataOrigin;
  steps: DemoStep[];
}
