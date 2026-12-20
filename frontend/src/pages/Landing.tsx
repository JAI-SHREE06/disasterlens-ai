import { Link } from "react-router-dom";
import { ArrowRight, Camera, Layers, MapPin, ShieldCheck } from "lucide-react";

export function Landing() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 sm:py-16">
      <div className="rounded-3xl border border-white/10 bg-gradient-to-br from-[#152C57] via-[#0F244A] to-[#0B1B3A] p-6 sm:p-12">
        <div className="inline-flex items-center gap-2 rounded-full border border-[#22D3EE]/35 bg-[#22D3EE]/10 px-3 py-1 text-xs font-medium text-[#22D3EE]">
          <span>DIS01 Hackathon Prototype</span>
          <span className="text-white/40">&bull;</span>
          <span>Demo data labelled honestly</span>
        </div>

        <h1 className="mt-5 max-w-3xl text-3xl font-extrabold tracking-tight text-white sm:text-5xl">
          Verify disaster reports against <span className="text-[#22D3EE]">physical-world evidence</span> — before you forward.
        </h1>

        <p className="mt-4 max-w-2xl text-base leading-relaxed text-white/75 sm:text-lg">
          DisasterLens AI is an explainable disaster intelligence platform, <strong className="text-white">not</strong> a
          black-box fake-news classifier. It collapses viral copy-storms, cross-checks claims against rainfall,
          earthquakes, and archived media, and tells citizens what is safe to act on.
        </p>

        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            to="/dashboard"
            className="inline-flex items-center gap-2 rounded-xl bg-[#FF7A1A] px-5 py-3 text-sm font-semibold text-[#0B1B3A] shadow-lg shadow-[#FF7A1A]/25 transition hover:bg-[#ff8c38]"
          >
            Open Live Dashboard <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            to="/submit"
            className="inline-flex items-center gap-2 rounded-xl border border-[#22D3EE]/40 bg-[#152C57] px-5 py-3 text-sm font-semibold text-[#22D3EE] transition hover:bg-[#193568]"
          >
            <Camera className="h-4 w-4" /> Submit Witness Report
          </Link>
        </div>
      </div>

      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          {
            icon: <Layers className="h-5 w-5 text-[#22D3EE]" />,
            title: "Echo Collapse",
            desc: "Turns 40 panicked forwards across English, Tamil, and Hindi into 1 source cluster.",
          },
          {
            icon: <MapPin className="h-5 w-5 text-[#34D399]" />,
            title: "GeoTruth Checks",
            desc: "Planned for M3: Open-Meteo 72h rainfall & USGS earthquake verification with exact numbers.",
          },
          {
            icon: <Camera className="h-5 w-5 text-[#FBBF24]" />,
            title: "Witness & Déjà Vu",
            desc: "Planned for M4: SHA-256 stamped field uploads, perceptual hashing, and multilingual OCR.",
          },
          {
            icon: <ShieldCheck className="h-5 w-5 text-[#FF7A1A]" />,
            title: "Action Signal",
            desc: "Always outputs Act Now, Verify First, or Don't Forward with what would change the verdict.",
          },
        ].map((card) => (
          <div key={card.title} className="rounded-2xl border border-white/10 bg-[#152C57] p-5">
            <div className="mb-3 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#0B1B3A]">
              {card.icon}
            </div>
            <h2 className="text-base font-semibold text-white">{card.title}</h2>
            <p className="mt-1.5 text-sm leading-relaxed text-white/70">{card.desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
