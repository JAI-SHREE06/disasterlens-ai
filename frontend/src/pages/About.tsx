export function AboutPage() {
  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-10 sm:px-6">
      <div className="rounded-2xl border border-white/10 bg-[#152C57] p-6">
        <h1 className="text-2xl font-bold text-white">About This Prototype</h1>
        <p className="mt-2 text-sm leading-relaxed text-white/75">
          DisasterLens AI is an explainable, evidence-based disaster verification platform for hackathon track{" "}
          <strong>DIS01</strong>. Every data source carries a <strong>Live</strong> or <strong>Demo data</strong>{" "}
          badge. No invented statistics, accuracy numbers, or performance claims appear anywhere in this app or docs.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-2xl border border-[#34D399]/30 bg-[#152C57] p-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-[#34D399]">Live in This Prototype</h2>
          <ul className="mt-3 space-y-2 text-sm text-white/80">
            <li>&bull; Multilingual Claim Atoms extraction (English, Tamil, Hindi)</li>
            <li>&bull; Disaster DNA &amp; Echo Collapse duplicate clustering (cosine similarity threshold 0.75)</li>
            <li>&bull; GeoTruth checks: Open-Meteo 72h rainfall, USGS earthquake feed, cached/throttled Nominatim</li>
            <li>&bull; Media Déjà Vu perceptual hashing &amp; EasyOCR hooks (en/ta/hi)</li>
            <li>&bull; Witness Mode (SHA-256 hash, GPS, timestamp stamping)</li>
            <li>&bull; TruthTimeline event log &amp; staleness expiry (e.g., road closed after 6 hours)</li>
            <li>&bull; Credibility Engine (0.3 / 0.4 / 0.3), Action Signal, Volunteer Queue, Share Cards (EN/TA/HI)</li>
          </ul>
        </div>
        <div className="rounded-2xl border border-[#FBBF24]/30 bg-[#152C57] p-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-[#FBBF24]">Planned (Beyond Prototype)</h2>
          <ul className="mt-3 space-y-2 text-sm text-white/80">
            <li>&bull; Satellite imagery change detection &amp; flood-extent segmentation</li>
            <li>&bull; Real-time river gauge &amp; reservoir telemetry feeds</li>
            <li>&bull; Official CAP / government emergency alert feed ingestion</li>
            <li>&bull; Deepfake &amp; synthetic media forensic detection</li>
          </ul>
        </div>
      </div>

      <div className="rounded-2xl border border-white/10 bg-[#152C57] p-5 text-sm text-white/75">
        <strong className="text-white">Honesty Policy:</strong> DisasterLens AI never emits a bare{" "}
        <em>Fake / Real</em> label. When evidence is insufficient, it explicitly states{" "}
        <em>&ldquo;Not enough evidence&rdquo;</em> and lists what evidence would change the verdict.
      </div>
    </div>
  );
}
