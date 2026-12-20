import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, ShieldAlert } from "lucide-react";
import { getVolunteerQueue, submitVolunteerReview } from "../api/client";
import type { ClaimStatus, ClusterSummary } from "../types";
import { ActionSignalBadge, DnaBadge, OriginBadge, StatusBadge } from "../components/Badges";

export function VolunteerQueuePage() {
  const [items, setItems] = useState<ClusterSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [reviewerName, setReviewerName] = useState("Field Volunteer");
  const [verdict, setVerdict] = useState<ClaimStatus>("Conflicting");
  const [notes, setNotes] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);

  async function loadQueue() {
    setLoading(true);
    try {
      const data = await getVolunteerQueue();
      setItems(data);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadQueue();
  }, []);

  async function handleReview(e: FormEvent) {
    e.preventDefault();
    if (!selectedId) return;
    setFeedback(null);
    await submitVolunteerReview({
      cluster_id: selectedId,
      reviewer_name: reviewerName,
      verdict,
      notes: notes || undefined,
    });
    setFeedback(`Review saved for cluster #${selectedId} → ${verdict}. TruthTimeline updated.`);
    setSelectedId(null);
    setNotes("");
    await loadQueue();
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold text-white sm:text-3xl">Volunteer Review Queue</h1>
        <p className="mt-1 text-sm text-white/70">
          Low-confidence, conflicting, and unverified echo clusters are routed here for human-in-the-loop verification.
        </p>
      </div>

      {feedback && (
        <div className="flex items-center gap-2 rounded-xl border border-[#34D399]/40 bg-[#34D399]/10 p-4 text-sm text-[#34D399]">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {feedback}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-3 lg:col-span-2">
          {loading ? (
            <div className="py-12 text-center text-sm text-white/60">Loading volunteer queue...</div>
          ) : items.length === 0 ? (
            <div className="rounded-2xl border border-white/10 bg-[#152C57] p-8 text-center text-sm text-white/65">
              Queue is clear! No low-confidence or conflicting clusters waiting.
            </div>
          ) : (
            items.map((c) => (
              <div
                key={c.id}
                className={`rounded-2xl border p-4 transition ${
                  selectedId === c.id
                    ? "border-[#22D3EE] bg-[#1A3568]"
                    : "border-white/10 bg-[#152C57]"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <ActionSignalBadge signal={c.action_signal} />
                    <StatusBadge status={c.status} />
                    <OriginBadge origin={c.data_origin} />
                  </div>
                  <DnaBadge code={c.dna_fingerprint} />
                </div>
                <h2 className="mt-2.5 text-base font-semibold text-white">{c.title}</h2>
                <p className="mt-1 text-xs text-white/75">{c.explanation}</p>
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-3">
                  <span className="text-xs text-white/60">
                    {c.total_reports} report(s) &bull; {c.independent_sources} independent source(s)
                  </span>
                  <div className="flex items-center gap-2">
                    <Link
                      to={`/clusters/${c.id}`}
                      className="rounded-lg border border-white/15 px-3 py-1.5 text-xs font-medium text-white/80 hover:text-white"
                    >
                      Inspect
                    </Link>
                    <button
                      type="button"
                      onClick={() => setSelectedId(c.id)}
                      className="rounded-lg bg-[#FF7A1A] px-3 py-1.5 text-xs font-semibold text-[#0B1B3A]"
                    >
                      Review
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>

        <aside className="rounded-2xl border border-white/10 bg-[#152C57] p-5 h-fit sticky top-20">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <ShieldAlert className="h-4 w-4 text-[#FF7A1A]" />
            Submit Volunteer Review
          </div>
          {!selectedId ? (
            <p className="mt-3 text-xs text-white/60">
              Select a cluster from the queue on the left to record a human review verdict and log it to TruthTimeline.
            </p>
          ) : (
            <form onSubmit={handleReview} className="mt-4 space-y-3">
              <div className="rounded-lg bg-[#0B1B3A] px-3 py-2 text-xs text-[#22D3EE]">
                Reviewing Cluster #{selectedId}
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-wider text-white/65">Reviewer Name</label>
                <input
                  required
                  value={reviewerName}
                  onChange={(e) => setReviewerName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-[#0B1B3A] px-3 py-2 text-sm text-white focus:border-[#22D3EE] focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-wider text-white/65">Verdict Status</label>
                <select
                  value={verdict}
                  onChange={(e) => setVerdict(e.target.value as ClaimStatus)}
                  className="mt-1 w-full rounded-lg border border-white/15 bg-[#0B1B3A] px-3 py-2 text-sm text-white focus:border-[#22D3EE] focus:outline-none"
                >
                  <option value="Corroborated">Corroborated</option>
                  <option value="Unverified">Unverified</option>
                  <option value="Conflicting">Conflicting</option>
                  <option value="Outdated">Outdated</option>
                </select>
              </div>
              <div>
                <label className="block text-[11px] uppercase tracking-wider text-white/65">Evidence Notes</label>
                <textarea
                  rows={3}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Describe what you checked (local call, landmark, photo date, advisory)..."
                  className="mt-1 w-full rounded-lg border border-white/15 bg-[#0B1B3A] p-2.5 text-sm text-white focus:border-[#22D3EE] focus:outline-none"
                />
              </div>
              <button
                type="submit"
                className="w-full rounded-xl bg-[#FF7A1A] py-2.5 text-sm font-semibold text-[#0B1B3A] hover:bg-[#ff8c38]"
              >
                Save Review & Update Timeline
              </button>
            </form>
          )}
        </aside>
      </div>
    </div>
  );
}
