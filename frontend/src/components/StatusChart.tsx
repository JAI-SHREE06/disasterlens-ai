import { ArcElement, Chart as ChartJS, Legend, Tooltip } from "chart.js";
import { Doughnut } from "react-chartjs-2";
import type { DashboardStats } from "../types";

ChartJS.register(ArcElement, Tooltip, Legend);

export function StatusChart({ stats }: { stats: DashboardStats }) {
  const data = {
    labels: ["Corroborated", "Unverified", "Conflicting", "Outdated"],
    datasets: [
      {
        data: [
          stats.by_status.Corroborated,
          stats.by_status.Unverified,
          stats.by_status.Conflicting,
          stats.by_status.Outdated,
        ],
        backgroundColor: ["#34D399", "#FBBF24", "#F43F5E", "#8B5CF6"],
        borderColor: "#152C57",
        borderWidth: 3,
      },
    ],
  };

  return (
    <div className="rounded-2xl border border-white/10 bg-[#152C57] p-4 sm:p-5">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-white/80">
          Clusters by Status
        </h2>
        <span className="text-xs text-white/50">{stats.total_clusters} total</span>
      </div>
      <div className="mx-auto h-56 max-w-[260px]">
        <Doughnut
          data={data}
          options={{
            maintainAspectRatio: false,
            cutout: "66%",
            plugins: {
              legend: {
                position: "bottom",
                labels: { color: "rgba(255,255,255,0.8)", boxWidth: 10, padding: 12 },
              },
            },
          }}
        />
      </div>
    </div>
  );
}
