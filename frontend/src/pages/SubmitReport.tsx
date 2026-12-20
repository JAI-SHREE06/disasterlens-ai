import { ChangeEvent, FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Camera, CheckCircle2, MapPin, ShieldCheck } from "lucide-react";
import { createReport, uploadReportMedia } from "../api/client";

async function sha256Hex(file: File): Promise<string> {
  const buffer = await file.arrayBuffer();
  const hashBuffer = await crypto.subtle.digest("SHA-256", buffer);
  return Array.from(new Uint8Array(hashBuffer))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export function SubmitReport() {
  const navigate = useNavigate();
  const [text, setText] = useState("");
  const [location, setLocation] = useState("");
  const [sourceDomain, setSourceDomain] = useState("citizen-live.example");
  const [accountHandle, setAccountHandle] = useState("@citizen_field");
  const [lat, setLat] = useState<string>("");
  const [lon, setLon] = useState<string>("");
  const [file, setFile] = useState<File | null>(null);
  const [sha256, setSha256] = useState<string>("");
  const [timestamp, setTimestamp] = useState<string>("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  function captureGps() {
    if (!navigator.geolocation) {
      setMessage("Geolocation is not supported in this browser.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(pos.coords.latitude.toFixed(5));
        setLon(pos.coords.longitude.toFixed(5));
        setTimestamp(new Date().toISOString());
        setMessage("GPS coordinates and timestamp captured for Witness stamping.");
      },
      () => setMessage("Could not access GPS permission; you can enter coordinates manually.")
    );
  }

  async function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    const selected = e.target.files?.[0] ?? null;
    setFile(selected);
    setSha256("");
    if (selected) {
      const digest = await sha256Hex(selected);
      setSha256(digest);
      if (!timestamp) setTimestamp(new Date().toISOString());
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setMessage(null);
    try {
      const stamped = Boolean((lat && lon) || sha256);
      const report = await createReport({
        text,
        source_domain: sourceDomain,
        account_handle: accountHandle,
        claimed_location: location || undefined,
        lat: lat ? Number(lat) : undefined,
        lon: lon ? Number(lon) : undefined,
        witness_stamped: stamped,
        witness_timestamp: timestamp || undefined,
        media_sha256: sha256 || undefined,
        data_origin: "live",
      });

      if (file) {
        await uploadReportMedia(report.id, file, {
          witness_stamped: stamped,
          gps_lat: lat ? Number(lat) : undefined,
          gps_lon: lon ? Number(lon) : undefined,
          client_sha256: sha256 || undefined,
          captured_at: timestamp || undefined,
        });
      }

      setMessage(`Report #${report.id} verified & saved as Live.`);
      if (report.cluster_id) {
        navigate(`/clusters/${report.cluster_id}`);
      }
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Submission failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-bold text-white">Submit Report / Witness Mode</h1>
        {(sha256 || (lat && lon)) && (
          <span className="inline-flex items-center gap-1 rounded-full border border-[#34D399]/50 bg-[#34D399]/15 px-3 py-1 text-xs font-semibold text-[#34D399]">
            <ShieldCheck className="h-3.5 w-3.5" /> Ready to Stamp
          </span>
        )}
      </div>
      <p className="mt-1 text-sm text-white/70">
        Attach a photo/video with browser GPS, timestamp, and client-side SHA-256 hash. Stamped witness media receives
        higher evidence weight and runs through Media Déjà Vu + EasyOCR checks.
      </p>

      <form onSubmit={handleSubmit} className="mt-6 space-y-4 rounded-2xl border border-white/10 bg-[#152C57] p-5 sm:p-6">
        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-white/70">
            Report Description (English, Tamil, or Hindi)
          </label>
          <textarea
            required
            minLength={5}
            rows={4}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Describe what you directly see, including landmark and approximate water/damage level..."
            className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#0B1B3A] p-3 text-sm text-white placeholder-white/40 focus:border-[#22D3EE] focus:outline-none"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-white/70">
              Claimed Location
            </label>
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="e.g., Velachery, Chennai"
              className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#0B1B3A] px-3 py-2 text-sm text-white placeholder-white/40 focus:border-[#22D3EE] focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-white/70">
              Account Handle
            </label>
            <input
              type="text"
              value={accountHandle}
              onChange={(e) => setAccountHandle(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#0B1B3A] px-3 py-2 text-sm text-white focus:border-[#22D3EE] focus:outline-none"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-white/70">Source Domain</label>
            <input
              type="text"
              value={sourceDomain}
              onChange={(e) => setSourceDomain(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#0B1B3A] px-3 py-2 text-sm text-white focus:border-[#22D3EE] focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-white/70">Latitude</label>
            <input
              type="text"
              value={lat}
              onChange={(e) => setLat(e.target.value)}
              placeholder="12.9784"
              className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#0B1B3A] px-3 py-2 text-sm text-white focus:border-[#22D3EE] focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-white/70">Longitude</label>
            <input
              type="text"
              value={lon}
              onChange={(e) => setLon(e.target.value)}
              placeholder="80.2209"
              className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#0B1B3A] px-3 py-2 text-sm text-white focus:border-[#22D3EE] focus:outline-none"
            />
          </div>
        </div>

        <div className="rounded-xl border border-dashed border-[#22D3EE]/40 bg-[#0B1B3A] p-4">
          <label className="flex cursor-pointer items-center gap-2 text-sm font-medium text-[#22D3EE]">
            <Camera className="h-4 w-4" />
            <span>{file ? `Attached: ${file.name}` : "Attach Photo / Video (Optional — computes SHA-256)"}</span>
            <input type="file" accept="image/*,video/*" onChange={(e) => void handleFileChange(e)} className="hidden" />
          </label>
          {sha256 && (
            <div className="mt-2 break-all font-mono text-[11px] text-[#34D399]">
              SHA-256: {sha256}
            </div>
          )}
          {timestamp && (
            <div className="mt-1 font-mono text-[11px] text-white/60">
              Timestamp: {timestamp}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-3 pt-2">
          <button
            type="button"
            onClick={captureGps}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#22D3EE]/40 bg-[#0B1B3A] px-4 py-2 text-xs font-semibold text-[#22D3EE]"
          >
            <MapPin className="h-4 w-4" /> Capture Browser GPS
          </button>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#FF7A1A] px-5 py-2.5 text-sm font-semibold text-[#0B1B3A] hover:bg-[#ff8c38] disabled:opacity-60"
          >
            <CheckCircle2 className="h-4 w-4" /> {submitting ? "Verifying & Submitting..." : "Submit Report"}
          </button>
        </div>

        {message && <p className="text-sm text-[#22D3EE]">{message}</p>}
      </form>
    </div>
  );
}
