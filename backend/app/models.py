from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    domain: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="citizen")
    reliability_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    reports: Mapped[list["Report"]] = relationship(back_populates="source")


class Cluster(Base):
    __tablename__ = "clusters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cluster_key: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    dna_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    centroid_vector_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, default="other", index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="Unverified", index=True)
    action_signal: Mapped[str] = mapped_column(String(32), nullable=False, default="Verify First", index=True)
    credibility_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_breakdown_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="Not enough evidence yet.")
    what_would_change: Mapped[str] = mapped_column(Text, nullable=False, default="")
    primary_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    primary_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False, default="live", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    reports: Mapped[list["Report"]] = relationship(back_populates="cluster", cascade="all, delete-orphan")
    claim_atoms: Mapped[list["ClaimAtom"]] = relationship(back_populates="cluster", cascade="all, delete-orphan")
    evidence_checks: Mapped[list["EvidenceCheck"]] = relationship(
        back_populates="cluster", cascade="all, delete-orphan"
    )
    timeline_events: Mapped[list["TimelineEvent"]] = relationship(
        back_populates="cluster", cascade="all, delete-orphan"
    )
    volunteer_reviews: Mapped[list["VolunteerReview"]] = relationship(
        back_populates="cluster", cascade="all, delete-orphan"
    )


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cluster_id: Mapped[int | None] = mapped_column(ForeignKey("clusters.id"), nullable=True, index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id"), nullable=True, index=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(12), nullable=False, default="en", index=True)
    dna_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    embedding_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_domain: Mapped[str] = mapped_column(String(160), nullable=False, default="demo-citizen.example")
    account_handle: Mapped[str] = mapped_column(String(120), nullable=False, default="@anonymous")
    claimed_location: Mapped[str | None] = mapped_column(String(240), nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    witness_stamped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    witness_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    media_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_echo_copy: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False, default="live", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    cluster: Mapped["Cluster | None"] = relationship(back_populates="reports")
    source: Mapped["Source | None"] = relationship(back_populates="reports")
    claim_atoms: Mapped[list["ClaimAtom"]] = relationship(back_populates="report", cascade="all, delete-orphan")
    media_items: Mapped[list["MediaItem"]] = relationship(back_populates="report", cascade="all, delete-orphan")


class ClaimAtom(Base):
    __tablename__ = "claim_atoms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), nullable=False, index=True)
    cluster_id: Mapped[int | None] = mapped_column(ForeignKey("clusters.id"), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, default="other")
    place: Mapped[str | None] = mapped_column(String(200), nullable=True)
    time_ref: Mapped[str | None] = mapped_column(String(120), nullable=True)
    severity: Mapped[str | None] = mapped_column(String(32), nullable=True)
    need: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="Unverified")
    evidence_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_stale: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    report: Mapped["Report"] = relationship(back_populates="claim_atoms")
    cluster: Mapped["Cluster | None"] = relationship(back_populates="claim_atoms")
    timeline_events: Mapped[list["TimelineEvent"]] = relationship(
        back_populates="claim_atom", cascade="all, delete-orphan"
    )


class MediaItem(Base):
    __tablename__ = "media_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), nullable=False, index=True)
    file_path: Mapped[str] = mapped_column(String(400), nullable=False)
    media_type: Mapped[str] = mapped_column(String(64), nullable=False, default="image")
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    phash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    dejavu_match_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    dejavu_similarity: Mapped[float | None] = mapped_column(Float, nullable=True)
    dejavu_status: Mapped[str] = mapped_column(String(32), nullable=False, default="No match found")
    witness_stamped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    gps_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    gps_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    report: Mapped["Report"] = relationship(back_populates="media_items")


class EvidenceCheck(Base):
    __tablename__ = "evidence_checks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("clusters.id"), nullable=False, index=True)
    check_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    result: Mapped[str] = mapped_column(String(32), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    details_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    data_origin: Mapped[str] = mapped_column(String(16), nullable=False, default="demo")
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    cluster: Mapped["Cluster"] = relationship(back_populates="evidence_checks")


class TimelineEvent(Base):
    __tablename__ = "timeline_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    claim_atom_id: Mapped[int | None] = mapped_column(ForeignKey("claim_atoms.id"), nullable=True, index=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("clusters.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    claim_atom: Mapped["ClaimAtom | None"] = relationship(back_populates="timeline_events")
    cluster: Mapped["Cluster"] = relationship(back_populates="timeline_events")


class VolunteerReview(Base):
    __tablename__ = "volunteer_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("clusters.id"), nullable=False, index=True)
    claim_atom_id: Mapped[int | None] = mapped_column(ForeignKey("claim_atoms.id"), nullable=True)
    reviewer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    verdict: Mapped[str] = mapped_column(String(32), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    cluster: Mapped["Cluster"] = relationship(back_populates="volunteer_reviews")


class GeocodeCache(Base):
    __tablename__ = "geocode_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    query_key: Mapped[str] = mapped_column(String(240), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(400), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    country_code: Mapped[str | None] = mapped_column(String(12), nullable=True)
    cached_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
