import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Download } from "lucide-react";
import { shareCardUrl } from "../api/client";

const LANGS: Array<{ code: "en" | "ta" | "hi"; label: string }> = [
  { code: "en", label: "English (EN)" },
  { code: "ta", label: "தமிழ் (TA)" },
  { code: "hi", label: "हिन्दी (HI)" },
];

export function ShareCardPage() {
  const { id } = useParams();
  const clusterId = Number(id);
  const [lang, setLang] = useState<"en" | "ta" | "hi">("en");
  const url = shareCardUrl(clusterId, lang);

  return (
    <div className="mx-auto max-w-4xl space-y-5 px-4 py-6 sm:px-6">
      <Link to={`/clusters/${clusterId}`} className="inline-flex items-center gap-1.5 text-sm text-[#22D3EE] hover:underline">
        <ArrowLeft className="h-4 w-4" /> Back to Cluster #{clusterId}
      </Link>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">WhatsApp Share Card</h1>
          <p className="mt-1 text-sm text-white/70">
            Generated PNG using fixed localized template strings — ready to share before rumors spread.
          </p>
        </div>
        <a
          href={url}
          download={`disasterlens_cluster_${clusterId}_${lang}.png`}
          className="inline-flex items-center gap-2 rounded-xl bg-[#FF7A1A] px-4 py-2.5 text-sm font-semibold text-[#0B1B3A] hover:bg-[#ff8c38]"
        >
          <Download className="h-4 w-4" /> Download PNG
        </a>
      </div>

      <div className="flex flex-wrap gap-2">
        {LANGS.map((l) => (
          <button
            key={l.code}
            type="button"
            onClick={() => setLang(l.code)}
            className={`rounded-xl border px-4 py-2 text-sm font-medium transition ${
              lang === l.code
                ? "border-[#22D3EE] bg-[#22D3EE]/15 text-[#22D3EE]"
                : "border-white/15 bg-[#152C57] text-white/75 hover:text-white"
            }`}
          >
            {l.label}
          </button>
        ))}
      </div>

      <div className="overflow-hidden rounded-2xl border border-white/10 bg-[#152C57] p-4">
        <img
          src={url}
          alt={`DisasterLens Share Card (${lang})`}
          className="mx-auto max-h-[640px] w-auto rounded-xl border border-white/10 shadow-2xl"
        />
      </div>
    </div>
  );
}
