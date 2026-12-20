import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CheckCircle2, Clock, Image as ImageIcon, Layers, Share2, ShieldAlert } from "lucide-react";
import { getClusterDetail } from "../api/client";
import type { ClusterDetail } from "../types";
import { ActionSignalBadge, DnaBadge, OriginBadge, StatusBadge } from "../components/Badges";

export function ClusterDetailPage() {
  const { id } = useParams();
  const [cluster, setCluster] = useState<ClusterDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    getClusterDetail(Number(id))
      .then(setCluster)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load cluster"));
  }, [id]);

  if (error) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10">
        <Link to="/dashboard" className="inline-flex items-center gap-1.5 text-sm text-[#22D3EE]">
          <ArrowLeft className="h-4 w-4" /> Back to Dashboard
        </Link>
        <div className="mt-4 rounded-2xl border border-[#F43F5E]/40 bg-[#F43F5E]/10 p-6 text-sm text-[#F43F5E]">
          {error}
        </div>
      </div>
    );
  }

  if (!cluster) {
    return <div className="py-16 text-center text-sm text-white/60">Loading cluster detail...</div>;
  }

  const breakdown = cluster.score_breakdown_json ?? {};
  const srcRel = typeof breakdown.source_reliability === "number" ? breakdown.source_reliability : null;
  const supEv = typeof breakdown.supporting_evidence === "number" ? breakdown.supporting_evidence : null;
  const cons = typeof breakdown.consistency === "number" ? breakdown.consistency : null;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/dashboard" className="inline-flex items-center gap-1.5 text-sm text-[#22D3EE] hover:underline">
          <ArrowLeft className="h-4 w-4" /> Back to Live Dashboard
        </Link>
        <Link
          to={`/cards/${cluster.id}`}
          className="inline-flex items-center gap-2 rounded-xl bg-[#FF7A1A] px-4 py-2 text-xs font-semibold text-[#0B1B3A] hover:bg-[#ff8c38]"
        >
          <Share2 className="h-4 w-4" /> Generate Share Card (EN / TA / HI)
        </Link>
      </div>

      <div className="rounded-2xl border border-white/10 bg-[#152C57] p-5 sm:p-6">
        <div className="flex flex-wrap items-center gap-2">
          <ActionSignalBadge signal={cluster.action_signal} />
          <StatusBadge status={cluster.status} />
          <OriginBadge origin={cluster.data_origin} />
          <DnaBadge code={cluster.dna_fingerprint} />
        </div>
        <h1 className="mt-3 text-xl font-bold text-white sm:text-2xl">{cluster.title}</h1>
        <p className="mt-2 text-sm leading-relaxed text-white/80">{cluster.explanation}</p>

        <div className="mt-4 rounded-xl border border-[#22D3EE]/30 bg-[#0B1B3A] p-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#22D3EE]">
            What evidence would change this verdict
          </div>
          <p className="mt-1 text-sm text-white/85">
            {cluster.what_would_change || "Additional independent sources or physical-world evidence."}
          </p>
        </div>

        {(srcRel !== null || supEv !== null || cons !== null) && (
          <div className="mt-5 grid gap-3 sm:grid-cols-3">
            <ScoreBar label="Source Reliability (0.3)" value={srcRel ?? 0} color="#22D3EE" />
            <ScoreBar label="Supporting Evidence (0.4)" value={supEv ?? 0} color="#34D399" />
            <ScoreBar label="Consistency (0.3)" value={cons ?? 0} color="#FF7A1A" />
          </div>
        )}

        <div className="mt-4 flex flex-wrap gap-4 text-xs text-white/70">
          <span className="inline-flex items-center gap-1.5">
            <Layers className="h-4 w-4 text-[#22D3EE]" />
            {cluster.total_reports} reports &rarr; {cluster.independent_sources} independent source(s) (
            {cluster.echo_copies} echo copies excluded)
          </span>
          {cluster.credibility_score !== null ? (
            <span>
              Weighted Evidence Score:{" "}
              <strong className="text-white">{Math.round(cluster.credibility_score * 100)}/100</strong>
            </span>
          ) : (
            <span className="text-[#FBBF24]">Not enough evidence for a numerical score</span>
          )}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-2xl border border-white/10 bg-[#152C57] p-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-white/80">
            Evidence Checks (GeoTruth / Alerts / Media)
          </h2>
          <div className="mt-3 space-y-3">
            {cluster.evidence_checks.length === 0 ? (
              <p className="text-sm text-white/55">Not enough evidence checks recorded yet.</p>
            ) : (
              cluster.evidence_checks.map((ev) => (
                <div key={ev.id} className="rounded-xl border border-white/10 bg-[#0B1B3A] p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs text-[#22D3EE]">{ev.check_type}</span>
                    <div className="flex items-center gap-2">
                      <OriginBadge origin={ev.data_origin} />
                      <span className="rounded bg-white/10 px-2 py-0.5 text-xs font-medium text-white">
                        {ev.result}
                      </span>
                    </div>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-white/80">{ev.summary}</p>
                </div>
              ))
            )}
          </div>
        </section>

        <section className="rounded-2xl border border-white/10 bg-[#152C57] p-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-white/80">TruthTimeline</h2>
          <div className="mt-3 max-h-80 space-y-3 overflow-y-auto pr-1">
            {cluster.timeline_events.map((ev) => (
              <div key={ev.id} className="flex gap-3 rounded-xl border border-white/10 bg-[#0B1B3A] p-3">
                <Clock className="mt-0.5 h-4 w-4 shrink-0 text-[#FF7A1A]" />
                <div>
                  <div className="text-xs font-semibold text-white">{ev.event_type}</div>
                  <p className="mt-0.5 text-xs text-white/75">{ev.description}</p>
                  <div className="mt-1 text-[11px] text-white/45">
                    {new Date(ev.created_at).toLocaleString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      {cluster.media_items.length > 0 && (
        <section className="rounded-2xl border border-white/10 bg-[#152C57] p-5">
          <h2 className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-white/80">
            <ImageIcon className="h-4 w-4 text-[#22D3EE]" /> Media Déjà Vu & OCR ({cluster.media_items.length})
          </h2>
          <div className="mt-3 space-y-2.5">
            {cluster.media_items.map((m) => (
              <div key={m.id} className="rounded-xl border border-white/10 bg-[#0B1B3A] p-3 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-[#22D3EE]">SHA-256: {m.sha256_hash.slice(0, 20)}…</span>
                  <div className="flex items-center gap-2">
                    {m.witness_stamped && (
                      <span className="rounded bg-[#34D399]/20 px-2 py-0.5 text-[#34D399]">Stamped</span>
                    )}
                    <span className="rounded bg-white/10 px-2 py-0.5 text-white">{m.dejavu_status}</span>
                  </div>
                </div>
                {m.ocr_text && <p className="mt-1.5 text-white/75">OCR text: {m.ocr_text}</p>}
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="rounded-2xl border border-white/10 bg-[#152C57] p-5">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-white/80">
          Claim Atoms ({cluster.claim_atoms.length})
        </h2>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[540px] text-left text-xs">
            <thead className="border-b border-white/10 text-white/55">
              <tr>
                <th className="py-2 pr-3">Event Type</th>
                <th className="py-2 pr-3">Place</th>
                <th className="py-2 pr-3">Time</th>
                <th className="py-2 pr-3">Need</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Stale?</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5 text-white/85">
              {cluster.claim_atoms.map((a) => (
                <tr key={a.id}>
                  <td className="py-2.5 pr-3 font-mono text-[#22D3EE]">{a.event_type}</td>
                  <td className="py-2.5 pr-3">{a.place ?? "—"}</td>
                  <td className="py-2.5 pr-3">{a.time_ref ?? "—"}</td>
                  <td className="py-2.5 pr-3">{a.need ?? "—"}</td>
                  <td className="py-2.5 pr-3">
                    <StatusBadge status={a.status} />
                  </td>
                  <td className="py-2.5">{a.is_stale ? "Outdated" : "Active"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="rounded-2xl border border-white/10 bg-[#152C57] p-5">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-white/80">
          Reports in Cluster ({cluster.reports.length})
        </h2>
        <div className="mt-3 max-h-96 space-y-2.5 overflow-y-auto pr-1">
          {cluster.reports.map((r) => (
            <div key={r.id} className="rounded-xl border border-white/10 bg-[#0B1B3A] p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-medium text-white">
                  {r.source_domain} &bull; <span className="text-white/60">{r.account_handle}</span>
                </span>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-white/10 px-1.5 py-0.5 uppercase text-white/75">{r.language}</span>
                  {r.witness_stamped && (
                    <span className="inline-flex items-center gap-1 rounded bg-[#34D399]/20 px-1.5 py-0.5 text-[#34D399]">
                      <CheckCircle2 className="h-3 w-3" /> Stamped
                    </span>
                  )}
                  {r.is_echo_copy && (
                    <span className="inline-flex items-center gap-1 rounded bg-[#FBBF24]/20 px-1.5 py-0.5 text-[#FBBF24]">
                      <ShieldAlert className="h-3 w-3" /> Echo copy
                    </span>
                  )}
                </div>
              </div>
              <p className="mt-1.5 text-white/85">{r.text}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function ScoreBar({ label, value, color }: { label: string; value: number; color: string }) {
  const pct = Math.max(0, Math.min(100, Math.round(value * 100)));
  return (
    <div className="rounded-xl border border-white/10 bg-[#0B1B3A] p-3">
      <div className="flex items-center justify-between text-[11px] text-white/70">
        <span>{label}</span>
        <strong className="text-white">{pct}%</strong>
      </div>
      <div className="mt-2 h-2 overflow-hidden rounded-full bg-white/10">
        <div className="h-full rounded-full transition-all" style={{ width: `${pct}%`, backgroundColor: color }} />
      </div>
    </div>
  );
}
