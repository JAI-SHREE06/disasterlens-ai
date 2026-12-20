import { Link } from "react-router-dom";
import { ArrowRight, Layers, Users } from "lucide-react";
import type { ClusterSummary } from "../types";
import { ActionSignalBadge, DnaBadge, OriginBadge, StatusBadge } from "./Badges";

export function ClusterCard({ cluster }: { cluster: ClusterSummary }) {
  const echoText =
    cluster.echo_copies > 0
      ? `${cluster.total_reports} copies → ${cluster.independent_sources} source cluster`
      : `${cluster.total_reports} report${cluster.total_reports === 1 ? "" : "s"} • ${cluster.independent_sources} source${cluster.independent_sources === 1 ? "" : "s"}`;

  return (
    <Link
      to={`/clusters/${cluster.id}`}
      className="group block rounded-2xl border border-white/10 bg-[#152C57] p-4 transition hover:border-[#22D3EE]/50 hover:bg-[#193568] sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <ActionSignalBadge signal={cluster.action_signal} />
          <StatusBadge status={cluster.status} />
          <OriginBadge origin={cluster.data_origin} />
        </div>
        <DnaBadge code={cluster.dna_fingerprint} />
      </div>

      <h3 className="mt-3 text-base font-semibold leading-snug text-white group-hover:text-[#22D3EE]">
        {cluster.title}
      </h3>

      <p className="mt-2 line-clamp-2 text-sm leading-relaxed text-white/75">{cluster.explanation}</p>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-white/10 pt-3 text-xs text-white/65">
        <div className="flex flex-wrap items-center gap-4">
          <span className="inline-flex items-center gap-1.5">
            <Layers className="h-3.5 w-3.5 text-[#22D3EE]" />
            {echoText}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <Users className="h-3.5 w-3.5 text-[#FF7A1A]" />
            {cluster.independent_sources} independent
          </span>
          {cluster.credibility_score !== null && (
            <span>
              Evidence score: <strong className="text-white">{Math.round(cluster.credibility_score * 100)}/100</strong>
            </span>
          )}
        </div>
        <span className="inline-flex items-center gap-1 font-medium text-[#FF7A1A]">
          Inspect <ArrowRight className="h-3.5 w-3.5 transition group-hover:translate-x-0.5" />
        </span>
      </div>
    </Link>
  );
}
