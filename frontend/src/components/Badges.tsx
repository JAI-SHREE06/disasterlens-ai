import { AlertTriangle, CheckCircle2, Clock, HelpCircle, ShieldCheck, ShieldOff } from "lucide-react";
import type { ActionSignal, ClaimStatus, DataOrigin } from "../types";

export function StatusBadge({ status }: { status: ClaimStatus }) {
  const map: Record<ClaimStatus, { cls: string; icon: JSX.Element }> = {
    Corroborated: {
      cls: "bg-emerald-500/15 text-[#34D399] border-[#34D399]/40",
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
    },
    Unverified: {
      cls: "bg-amber-400/15 text-[#FBBF24] border-[#FBBF24]/40",
      icon: <HelpCircle className="h-3.5 w-3.5" />,
    },
    Conflicting: {
      cls: "bg-rose-500/15 text-[#F43F5E] border-[#F43F5E]/40",
      icon: <AlertTriangle className="h-3.5 w-3.5" />,
    },
    Outdated: {
      cls: "bg-violet-500/15 text-[#8B5CF6] border-[#8B5CF6]/40",
      icon: <Clock className="h-3.5 w-3.5" />,
    },
  };
  const item = map[status] ?? map.Unverified;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${item.cls}`}>
      {item.icon}
      {status}
    </span>
  );
}

export function ActionSignalBadge({ signal }: { signal: ActionSignal }) {
  const map: Record<ActionSignal, { cls: string; icon: JSX.Element }> = {
    "Act Now": {
      cls: "bg-[#34D399]/20 text-[#34D399] border-[#34D399]/50",
      icon: <ShieldCheck className="h-3.5 w-3.5" />,
    },
    "Verify First": {
      cls: "bg-[#FBBF24]/20 text-[#FBBF24] border-[#FBBF24]/50",
      icon: <HelpCircle className="h-3.5 w-3.5" />,
    },
    "Don't Forward": {
      cls: "bg-[#F43F5E]/20 text-[#F43F5E] border-[#F43F5E]/50",
      icon: <ShieldOff className="h-3.5 w-3.5" />,
    },
  };
  const item = map[signal] ?? map["Verify First"];
  return (
    <span className={`inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-xs font-semibold tracking-wide ${item.cls}`}>
      {item.icon}
      {signal}
    </span>
  );
}

export function OriginBadge({ origin }: { origin: DataOrigin }) {
  if (origin === "live") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-[#22D3EE]/40 bg-[#22D3EE]/15 px-2 py-0.5 text-[11px] font-medium text-[#22D3EE]">
        <span className="h-1.5 w-1.5 rounded-full bg-[#22D3EE]" />
        Live
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-white/20 bg-white/10 px-2 py-0.5 text-[11px] font-medium text-white/80">
      <span className="h-1.5 w-1.5 rounded-full bg-[#FF7A1A]" />
      Demo data
    </span>
  );
}

export function DnaBadge({ code }: { code: string }) {
  return (
    <span className="inline-flex items-center rounded border border-[#22D3EE]/35 bg-[#22D3EE]/10 px-2 py-0.5 font-mono text-[11px] text-[#22D3EE]">
      {code}
    </span>
  );
}
