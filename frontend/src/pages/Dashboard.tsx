import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertCircle, Layers, Play, Radio, RefreshCw, RotateCcw, Search, ShieldAlert } from "lucide-react";
import { createReport, getClusters, getDashboardStats, getDemoScenario, resetDemoData } from "../api/client";
import type { ClusterSummary, DashboardStats } from "../types";
import { ClusterCard } from "../components/ClusterCard";
import { MapView } from "../components/MapView";
import { StatusChart } from "../components/StatusChart";

export function Dashboard() {
  const navigate = useNavigate();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [clusters, setClusters] = useState<ClusterSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [statusFilter, setStatusFilter] = useState("");
  const [signalFilter, setSignalFilter] = useState("");
  const [originFilter, setOriginFilter] = useState("");
  const [search, setSearch] = useState("");

  const [replaying, setReplaying] = useState(false);
  const [replayLog, setReplayLog] = useState<string | null>(null);

  async function loadData() {
    setLoading(true);
    setError(null);
    try {
      const [s, c] = await Promise.all([
        getDashboardStats(),
        getClusters({
          status: statusFilter || undefined,
          action_signal: signalFilter || undefined,
          data_origin: originFilter || undefined,
          search: search || undefined,
        }),
      ]);
      setStats(s);
      setClusters(c);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard data");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, signalFilter, originFilter]);

  async function runDemoScenario() {
    setReplaying(true);
    setReplayLog("Starting Chennai flood live replay (Demo data)...");
    try {
      const scenario = await getDemoScenario();
      for (let i = 0; i < scenario.steps.length; i++) {
        const step = scenario.steps[i];
        setReplayLog(`Step ${i + 1}/${scenario.steps.length}: ${step.label}...`);
        await createReport(step.payload);
        await loadData();
        await new Promise((r) => setTimeout(r, 700));
      }
      setReplayLog("Demo scenario replay complete. Check the collapsed EN/TA/HI echo cluster and official alerts!");
    } catch (err) {
      setReplayLog(err instanceof Error ? `Replay error: ${err.message}` : "Replay failed");
    } finally {
      setReplaying(false);
    }
  }

  async function handleResetDemo() {
    setReplayLog("Resetting Demo data...");
    await resetDemoData();
    await loadData();
    setReplayLog("Demo data reset to baseline Chennai flood scenario.");
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold text-white sm:text-3xl">Live Verification Dashboard</h1>
            <span className="inline-flex items-center gap-1 rounded-full border border-[#FF7A1A]/40 bg-[#FF7A1A]/15 px-2.5 py-0.5 text-[11px] font-medium text-[#FF7A1A]">
              Demo scenario seeded
            </span>
          </div>
          <p className="mt-1 text-sm text-white/65">
            Chennai monsoon flood dataset labelled <strong>Demo data</strong> alongside any newly submitted{" "}
            <strong>Live</strong> reports.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={replaying}
            onClick={() => void runDemoScenario()}
            className="inline-flex items-center gap-2 rounded-xl bg-[#FF7A1A] px-4 py-2 text-sm font-semibold text-[#0B1B3A] shadow-lg shadow-[#FF7A1A]/20 hover:bg-[#ff8c38] disabled:opacity-60"
          >
            <Play className="h-4 w-4" /> {replaying ? "Replaying..." : "Run Demo Scenario"}
          </button>
          <button
            type="button"
            disabled={replaying}
            onClick={() => void handleResetDemo()}
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-[#152C57] px-3 py-2 text-sm font-medium text-white/85 hover:border-[#22D3EE]/50"
            title="Reset demo data"
          >
            <RotateCcw className="h-4 w-4" /> Reset
          </button>
          <button
            type="button"
            onClick={() => void loadData()}
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-[#152C57] px-3 py-2 text-sm font-medium text-white hover:border-[#22D3EE]/50"
          >
            <RefreshCw className="h-4 w-4 text-[#22D3EE]" /> Refresh
          </button>
        </div>
      </div>

      {replayLog && (
        <div className="rounded-xl border border-[#22D3EE]/40 bg-[#22D3EE]/10 px-4 py-3 text-sm text-[#22D3EE]">
          {replayLog}
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-[#F43F5E]/40 bg-[#F43F5E]/10 p-4 text-sm text-[#F43F5E]">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}. Make sure the FastAPI backend is running on port 8000.</span>
        </div>
      )}

      {stats && (
        <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <StatCard
            label="Event Clusters"
            value={stats.total_clusters}
            sub={`${stats.by_data_origin.live} live • ${stats.by_data_origin.demo} demo`}
            icon={<Layers className="h-5 w-5 text-[#22D3EE]" />}
          />
          <StatCard
            label="Reports Ingested"
            value={stats.total_reports}
            sub="EN / TA / HI combined"
            icon={<Radio className="h-5 w-5 text-[#FF7A1A]" />}
          />
          <StatCard
            label="Echo Copies Collapsed"
            value={stats.echo_copies_collapsed}
            sub="Excluded from confirmations"
            icon={<Layers className="h-5 w-5 text-[#FBBF24]" />}
          />
          <StatCard
            label="Volunteer Queue"
            value={stats.volunteer_queue_count}
            sub="Low-confidence / conflicting"
            icon={<ShieldAlert className="h-5 w-5 text-[#F43F5E]" />}
          />
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <MapView clusters={clusters} onSelectCluster={(id) => navigate(`/clusters/${id}`)} />
        </div>
        <div>{stats ? <StatusChart stats={stats} /> : <div className="h-72 rounded-2xl bg-[#152C57]" />}</div>
      </div>

      <div className="rounded-2xl border border-white/10 bg-[#152C57] p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-white/45" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") void loadData();
              }}
              placeholder="Search title or DNA code (e.g. DNA-CH-9F11E8)..."
              className="w-full rounded-xl border border-white/15 bg-[#0B1B3A] py-2 pl-9 pr-3 text-sm text-white placeholder-white/40 focus:border-[#22D3EE] focus:outline-none"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-white/15 bg-[#0B1B3A] px-3 py-2 text-sm text-white focus:border-[#22D3EE] focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="Corroborated">Corroborated</option>
            <option value="Unverified">Unverified</option>
            <option value="Conflicting">Conflicting</option>
            <option value="Outdated">Outdated</option>
          </select>
          <select
            value={signalFilter}
            onChange={(e) => setSignalFilter(e.target.value)}
            className="rounded-xl border border-white/15 bg-[#0B1B3A] px-3 py-2 text-sm text-white focus:border-[#22D3EE] focus:outline-none"
          >
            <option value="">All Action Signals</option>
            <option value="Act Now">Act Now</option>
            <option value="Verify First">Verify First</option>
            <option value="Don't Forward">Don't Forward</option>
          </select>
          <select
            value={originFilter}
            onChange={(e) => setOriginFilter(e.target.value)}
            className="rounded-xl border border-white/15 bg-[#0B1B3A] px-3 py-2 text-sm text-white focus:border-[#22D3EE] focus:outline-none"
          >
            <option value="">Live + Demo</option>
            <option value="live">Live only</option>
            <option value="demo">Demo data only</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="py-12 text-center text-sm text-white/60">Loading verification clusters...</div>
      ) : clusters.length === 0 ? (
        <div className="rounded-2xl border border-white/10 bg-[#152C57] py-12 text-center text-sm text-white/60">
          No clusters match the current filters.
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {clusters.map((cluster) => (
            <ClusterCard key={cluster.id} cluster={cluster} />
          ))}
        </div>
      )}
    </div>
  );
}

function StatCard({
  label,
  value,
  sub,
  icon,
}: {
  label: string;
  value: number;
  sub: string;
  icon: JSX.Element;
}) {
  return (
    <div className="rounded-2xl border border-white/10 bg-[#152C57] p-4 sm:p-5">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium uppercase tracking-wider text-white/60">{label}</span>
        <div className="rounded-lg bg-[#0B1B3A] p-2">{icon}</div>
      </div>
      <div className="mt-2 text-2xl font-bold text-white sm:text-3xl">{value}</div>
      <div className="mt-1 text-xs text-white/55">{sub}</div>
    </div>
  );
}
