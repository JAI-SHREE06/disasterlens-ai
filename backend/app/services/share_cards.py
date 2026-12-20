import io
import textwrap
from pathlib import Path

from app.config import settings
from app.models import Cluster

TEMPLATES = {
    "en": {
        "brand": "DisasterLens AI • Verification Card",
        "status_label": "STATUS",
        "signal_label": "ACTION SIGNAL",
        "sources_label": "SOURCES",
        "dna_label": "DISASTER DNA",
        "change_label": "WHAT WOULD CHANGE THIS:",
        "origin_demo": "DATA ORIGIN: DEMO DATA",
        "origin_live": "DATA ORIGIN: LIVE REPORT",
        "footer": "Verify before you forward • Evidence-based, not a fake/real classifier",
    },
    "ta": {
        "brand": "DisasterLens AI • சரிபார்ப்பு அட்டை",
        "status_label": "நிலை",
        "signal_label": "செயல் குறிப்பு",
        "sources_label": "ஆதாரங்கள்",
        "dna_label": "DNA குறியீடு",
        "change_label": "இதை மாற்றக்கூடிய சான்று:",
        "origin_demo": "தரவு: மாதிரித் தரவு (Demo data)",
        "origin_live": "தரவு: நேரடி அறிக்கை (Live)",
        "footer": "பகிரும் முன் சரிபார்க்கவும் • ஆதார அடிப்படையிலான மதிப்பீடு",
    },
    "hi": {
        "brand": "DisasterLens AI • सत्यापन कार्ड",
        "status_label": "स्थिति",
        "signal_label": "कार्रवाई संकेत",
        "sources_label": "स्रोत",
        "dna_label": "DNA कोड",
        "change_label": "यह निर्णय कैसे बदल सकता है:",
        "origin_demo": "डेटा स्रोत: डेमो डेटा (Demo data)",
        "origin_live": "डेटा स्रोत: लाइव रिपोर्ट (Live)",
        "footer": "आगे भेजने से पहले जांचें • साक्ष्य-आधारित सत्यापन",
    },
}

SIGNAL_COLOR = {
    "Act Now": "#34D399",
    "Verify First": "#FBBF24",
    "Don't Forward": "#F43F5E",
}


def _load_font(size: int, lang: str):
    from PIL import ImageFont

    fonts_dir = Path(settings.data_dir) / "fonts"
    candidates = []
    if lang == "ta":
        candidates += [fonts_dir / "NotoSansTamil-Regular.ttf", Path("C:/Windows/Fonts/Nirmala.ttf")]
    elif lang == "hi":
        candidates += [fonts_dir / "NotoSansDevanagari-Regular.ttf", Path("C:/Windows/Fonts/Nirmala.ttf")]
    candidates += [
        fonts_dir / "Inter-Regular.ttf",
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for path in candidates:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def generate_share_card_png(
    cluster: Cluster,
    total_reports: int,
    independent_sources: int,
    lang: str = "en",
) -> bytes:
    """Generate a WhatsApp-sized 1080x1080 PNG share card using fixed localized templates."""
    from PIL import Image, ImageDraw

    locale = lang if lang in TEMPLATES else "en"
    tpl = TEMPLATES[locale]
    signal_hex = SIGNAL_COLOR.get(cluster.action_signal, "#22D3EE")

    img = Image.new("RGB", (1080, 1080), "#0B1B3A")
    draw = ImageDraw.Draw(img)

    # Outer accent border & panel
    draw.rectangle([(36, 36), (1044, 1044)], fill="#152C57", outline="#22D3EE", width=4)
    draw.rectangle([(36, 36), (1044, 136)], fill="#071226")

    f_brand = _load_font(34, locale)
    f_badge = _load_font(28, locale)
    f_title = _load_font(44, locale)
    f_body = _load_font(28, locale)
    f_small = _load_font(22, locale)

    draw.text((70, 68), tpl["brand"], fill="#22D3EE", font=f_brand)
    origin_text = tpl["origin_demo"] if cluster.data_origin == "demo" else tpl["origin_live"]
    draw.text((70, 165), origin_text, fill="#FF7A1A", font=f_small)

    # Action Signal banner
    draw.rounded_rectangle([(70, 215), (1010, 315)], radius=18, fill=signal_hex)
    draw.text(
        (100, 245),
        f"{tpl['signal_label']}: {cluster.action_signal.upper()}",
        fill="#0B1B3A",
        font=f_title,
    )

    # Cluster title
    y = 355
    for line in textwrap.wrap(cluster.title, width=32)[:3]:
        draw.text((70, y), line, fill="#FFFFFF", font=f_title)
        y += 56

    # Metadata cards
    y += 20
    draw.rounded_rectangle([(70, y), (520, y + 115)], radius=14, fill="#0B1B3A", outline="#22D3EE", width=2)
    draw.text((95, y + 18), tpl["status_label"], fill="#22D3EE", font=f_small)
    draw.text((95, y + 52), cluster.status, fill="#FFFFFF", font=f_badge)

    draw.rounded_rectangle([(550, y), (1010, y + 115)], radius=14, fill="#0B1B3A", outline="#FF7A1A", width=2)
    draw.text((575, y + 18), tpl["sources_label"], fill="#FF7A1A", font=f_small)
    draw.text(
        (575, y + 52),
        f"{total_reports} -> {independent_sources} independent",
        fill="#FFFFFF",
        font=f_badge,
    )

    # Explanation
    y += 150
    for line in textwrap.wrap(cluster.explanation, width=52)[:4]:
        draw.text((70, y), line, fill="#E2E8F0", font=f_body)
        y += 38

    # What would change
    y = max(y + 20, 810)
    draw.text((70, y), tpl["change_label"], fill="#22D3EE", font=f_small)
    y += 34
    for line in textwrap.wrap(cluster.what_would_change or "—", width=56)[:2]:
        draw.text((70, y), line, fill="#CBD5E1", font=f_small)
        y += 30

    # DNA + footer
    draw.line([(70, 945), (1010, 945)], fill="#22D3EE", width=2)
    draw.text((70, 968), f"{tpl['dna_label']}: {cluster.dna_fingerprint}", fill="#22D3EE", font=f_small)
    draw.text((430, 968), tpl["footer"][:48], fill="#94A3B8", font=f_small)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
