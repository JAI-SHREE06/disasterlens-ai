from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    domain: str
    source_type: str
    reliability_score: float
    notes: str | None = None


class SourceScoreUpdate(BaseModel):
    reliability_score: float = Field(..., ge=0.0, le=1.0)


class ReportCreate(BaseModel):
    text: str = Field(..., min_length=5, max_length=4000)
    source_domain: str = Field(default="citizen-live.example", max_length=160)
    account_handle: str = Field(default="@citizen_reporter", max_length=120)
    claimed_location: str | None = Field(default=None, max_length=240)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    language: str | None = Field(default=None, max_length=12)
    witness_stamped: bool = False
    witness_timestamp: datetime | None = None
    media_sha256: str | None = None
    echo_threshold: float | None = Field(default=None, ge=0.1, le=0.99)
    data_origin: str = Field(default="live", pattern="^(live|demo)$")


class MediaItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_id: int
    file_path: str
    media_type: str
    sha256_hash: str
    phash: str | None
    ocr_text: str | None
    dejavu_match_id: str | None
    dejavu_similarity: float | None
    dejavu_status: str
    witness_stamped: bool
    gps_lat: float | None
    gps_lon: float | None
    captured_at: datetime | None
    created_at: datetime


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cluster_id: int | None
    text: str
    language: str
    dna_fingerprint: str | None
    source_domain: str
    account_handle: str
    claimed_location: str | None
    lat: float | None
    lon: float | None
    witness_stamped: bool
    witness_timestamp: datetime | None
    media_sha256: str | None
    is_echo_copy: bool
    data_origin: str
    created_at: datetime


class ClaimAtomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_id: int
    cluster_id: int | None
    event_type: str
    place: str | None
    time_ref: str | None
    severity: str | None
    need: str | None
    status: str
    evidence_summary: str | None
    is_stale: bool
    expires_at: datetime | None
    created_at: datetime


class EvidenceCheckOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cluster_id: int
    check_type: str
    result: str
    summary: str
    details_json: dict[str, Any]
    data_origin: str
    checked_at: datetime


class TimelineEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_atom_id: int | None
    cluster_id: int
    event_type: str
    description: str
    previous_status: str | None
    new_status: str | None
    created_at: datetime


class VolunteerReviewCreate(BaseModel):
    cluster_id: int
    claim_atom_id: int | None = None
    reviewer_name: str = Field(..., min_length=2, max_length=120)
    verdict: str = Field(..., pattern="^(Corroborated|Unverified|Conflicting|Outdated)$")
    notes: str | None = Field(default=None, max_length=1000)


class VolunteerReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cluster_id: int
    claim_atom_id: int | None
    reviewer_name: str
    verdict: str
    notes: str | None
    created_at: datetime


class ClusterSummaryOut(BaseModel):
    id: int
    title: str
    dna_fingerprint: str
    event_type: str
    status: str
    action_signal: str
    credibility_score: float | None
    score_breakdown_json: dict[str, Any]
    explanation: str
    what_would_change: str
    primary_lat: float | None
    primary_lon: float | None
    data_origin: str
    total_reports: int
    independent_sources: int
    echo_copies: int
    updated_at: datetime


class ClusterDetailOut(ClusterSummaryOut):
    reports: list[ReportOut]
    claim_atoms: list[ClaimAtomOut]
    evidence_checks: list[EvidenceCheckOut]
    timeline_events: list[TimelineEventOut]
    media_items: list[MediaItemOut]
    volunteer_reviews: list[VolunteerReviewOut]


class DashboardStatsOut(BaseModel):
    total_clusters: int
    total_reports: int
    echo_copies_collapsed: int
    by_status: dict[str, int]
    by_action_signal: dict[str, int]
    by_data_origin: dict[str, int]
    volunteer_queue_count: int


class HealthOut(BaseModel):
    status: str
    app: str
    version: str
    database_backend: str
    embedding_backend: str
