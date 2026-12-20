import re
from datetime import datetime, timedelta, timezone
from typing import Any

# Multilingual keyword dictionaries for rule-based Claim Atom extraction (EN / TA / HI)
EVENT_KEYWORDS: dict[str, list[str]] = {
    "road_closed": [
        "road closed", "closed", "blocked", "underpass closed", "bridge closed", "impassable",
        "சாலை மூட", "மூடப்பட்டுள்ளது", "போக்குவரத்து மாற்றம்", "வழி மூட",
        "सड़क बंद", "रास्ता बंद", "अंडरपास बंद", "पुल बंद",
    ],
    "waterlogging": [
        "waterlogging", "water logged", "standing water", "knee-deep", "ankle-deep", "submerged road", "puddles",
        "மழைநீர் தேங்", "தண்ணீர் தேங்", "நீர் தேக்கம்",
        "जलभराव", "पानी भर", "सड़क पर पानी",
    ],
    "flood": [
        "flood", "flooding", "flooded", "dam", "breach", "collapsed", "reservoir", "overflow", "inundated", "boat",
        "வெள்ளம்", "அணை", "மதகு", "உடை", "ஏரி", "படகு",
        "बाढ़", "बांध", "डैम", "गेट टूट", "दीवार टूटी", "नाव",
    ],
    "heavy_rain": [
        "heavy rain", "rainfall", "downpour", "rain band", "monsoon", "storm", "rain",
        "கனமழை", "மழை", "புயல்",
        "भारी बारिश", "बारिश", "मूसलाधार", "तूफान",
    ],
    "earthquake": [
        "earthquake", "tremor", "quake", "seismic", "aftershock", "shaking",
        "நிலநடுக்கம்", "பூமி அதிர்வு",
        "भूकंप", "झटके", "धरती हिली",
    ],
    "cyclone": [
        "cyclone", "high tide", "rough waves", "gale", "coastal", "wind",
        "புயல்", "கடல் சீற்றம்", "அலை",
        "चक्रवात", "तेज़ हवा", "ऊंची लहरें",
    ],
    "power_outage": [
        "power outage", "power cut", "no electricity", "transformer", "blackout", "no power",
        "மின்தடை", "மின்சாரம் இல்லை",
        "बिजली गुल", "बिजली कटौती", "बिजली नहीं",
    ],
    "shelter": [
        "shelter", "relief centre", "relief center", "community hall", "camp", "evacuation center",
        "முகாம்", "பாதுகாப்பு மையம்", "நிவாரண மையம்",
        "आश्रय", "राहत शिविर", "कम्युनिटी हॉल",
    ],
    "transit_update": [
        "metro", "train", "suburban", "station", "shuttle", "bus stand", "operating normally",
        "மெட்ரோ", "ரயில்", "பேருந்து",
        "मेट्रो", "ट्रेन", "स्टेशन", "बस",
    ],
}

SEVERITY_KEYWORDS: dict[str, list[str]] = {
    "critical": ["collapsed", "breach", "massive", "urgent", "emergency", "immediately", "rescue", "உடை", "அவசரம்", "तुरंत", "भयंकर", "टूट"],
    "high": ["heavy", "severe", "completely", "submerged", "underwater", "கடும்", "கனமழை", "भारी", "गंभीर"],
    "moderate": ["moderate", "slowdown", "delays", "standing water", "மெதுவாக", "मध्यम", "देरी"],
    "low": ["minor", "mild", "shallow", "operating normally", "சிறிது", "हल्का", "सामान्य"],
}

NEED_KEYWORDS: dict[str, list[str]] = {
    "rescue/boat": ["rescue", "boat", "stranded", "evacuate", "மீட்பு", "படகு", "बचाव", "नाव"],
    "water": ["drinking water", "water", "குடிநீர்", "தண்ணீர்", "पीने का पानी"],
    "medicine": ["medicine", "medical", "doctor", "ambulance", "மருந்து", "மருத்துவம்", "दवा", "दवाई"],
    "food": ["food", "rations", "meal", "உணவு", "भोजन", "खाना"],
    "shelter": ["shelter", "dry mats", "camp", "முகாம்", "आश्रय"],
    "power/lighting": ["lights", "charging", "power", "மின்சாரம்", "लाइट", "चार्जिंग"],
}

KNOWN_PLACES = [
    ("Velachery", ["velachery", "vijayanagar", "kaiveli", "வேளச்சேரி", "विजयनगर", "वेलाचेरी"]),
    ("Chembarambakkam", ["chembarambakkam", "செம்பரம்பாக்கம்", "चेंबारामबक्कम", "चेम्बरमबक्कम"]),
    ("Madipakkam", ["madipakkam", "மடிப்பாக்கம்", "मडिपक्कम"]),
    ("T. Nagar", ["t. nagar", "t nagar", "g.n. chetty", "தி.நகர்", "टी नगर"]),
    ("Adyar", ["adyar", "tidel park", "அடையாறு", "अड्यार"]),
    ("Tambaram", ["tambaram", "தாம்பரம்", "ताम्बरम"]),
    ("Anna Nagar", ["anna nagar", "அண்ணா நகர்", "अन्ना नगर"]),
    ("Porur", ["porur", "போரூர்", "पोरूर"]),
    ("Marina Beach", ["marina", "மெரினா", "मरीना"]),
    ("Guindy", ["guindy", "கிண்டி", "गिंडी"]),
    ("Sholinganallur", ["sholinganallur", "omr", "சோழிங்கநல்லூர்", "शोलिंगनल्लूर"]),
    ("Mylapore", ["mylapore", "kapaleeshwarar", "மயிலாப்பூர்", "मायलापुर"]),
    ("Avadi", ["avadi", "ஆவடி", "अवादी"]),
    ("Saidapet", ["saidapet", "சைதாப்பேட்டை", "सैदापेट"]),
    ("Egmore", ["egmore", "எழும்பூர்", "एग्मोर"]),
    ("Poonamallee", ["poonamallee", "பூந்தமல்லி", "पूनमल्ली"]),
    ("Chennai", ["chennai", "சென்னை", "चेन्नई"]),
]

EXPIRY_HOURS: dict[str, int] = {
    "road_closed": 6,
    "transit_update": 6,
    "waterlogging": 12,
    "power_outage": 12,
    "flood": 24,
    "heavy_rain": 24,
    "cyclone": 24,
    "shelter": 24,
    "earthquake": 48,
    "other": 24,
}

TIME_PATTERNS = [
    r"\b\d+\s*(?:min|minute|minutes|hr|hrs|hour|hours|day|days)\s*ago\b",
    r"\bjust now\b",
    r"\bright now\b",
    r"\btoday\b",
    r"\bnext \d+ hours\b",
    r"\b\d{1,2}:\d{2}\s*(?:am|pm)?\b",
    r"இப்போது|இன்று|உடனே|உடனடி",
    r"अभी|तुरंत|आज|30 मिनट",
]


def detect_language(text: str, provided: str | None = None) -> str:
    if provided in {"en", "ta", "hi"}:
        return provided
    if any("\u0b80" <= ch <= "\u0bff" for ch in text):
        return "ta"
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "hi"
    try:
        from langdetect import detect

        code = detect(text)
        if code in {"ta", "hi", "en"}:
            return code
    except Exception:
        pass
    return "en"


def expiry_hours_for(event_type: str) -> int:
    return EXPIRY_HOURS.get(event_type, 24)


def extract_claim_atoms(text: str, claimed_location: str | None = None) -> list[dict[str, Any]]:
    """Rule-based extraction of checkable claim atoms (EN / TA / HI)."""
    lowered = text.lower()

    matched_events: list[str] = []
    for event_type, keywords in EVENT_KEYWORDS.items():
        if any(kw.lower() in lowered for kw in keywords):
            matched_events.append(event_type)
    if not matched_events:
        matched_events = ["other"]

    place = claimed_location
    if not place:
        for canonical, aliases in KNOWN_PLACES:
            if any(alias.lower() in lowered for alias in aliases):
                place = f"{canonical}, Chennai" if canonical != "Chennai" else "Chennai"
                break

    time_ref = None
    for pat in TIME_PATTERNS:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            time_ref = m.group(0)
            break

    severity = None
    for sev in ["critical", "high", "moderate", "low"]:
        if any(kw.lower() in lowered for kw in SEVERITY_KEYWORDS[sev]):
            severity = sev
            break

    needs: list[str] = []
    for need_name, keywords in NEED_KEYWORDS.items():
        if any(kw.lower() in lowered for kw in keywords):
            needs.append(need_name)
    need_str = ", ".join(needs) if needs else None

    now = datetime.now(timezone.utc)
    atoms: list[dict[str, Any]] = []
    # Return up to 3 distinct checkable atoms per report so mixed reports can be partly true
    for ev in matched_events[:3]:
        exp_h = expiry_hours_for(ev)
        atoms.append(
            {
                "event_type": ev,
                "place": place,
                "time_ref": time_ref,
                "severity": severity,
                "need": need_str,
                "status": "Unverified",
                "is_stale": False,
                "expires_at": now + timedelta(hours=exp_h),
            }
        )
    return atoms


def detect_road_conflict(texts: list[str]) -> bool:
    """Detect direct contradiction between 'closed/blocked/submerged' and 'open/passable/cleared'."""
    closed_markers = ["closed", "blocked", "impassable", "do not drive", "submerged", "மூட", "बंद"]
    open_markers = ["open to", "is open", "cleared", "operating normally", "moving normally", "திறக்க", "खुली", "खुला"]
    has_closed = any(any(m in t.lower() for m in closed_markers) for t in texts)
    has_open = any(any(m in t.lower() for m in open_markers) for t in texts)
    return has_closed and has_open
