from typing import Any
from sqlalchemy.orm import Session

from app.models.orm import (
    Crop,
    DoctorBlog,
    FarmerCommunity,
    GovernmentScheme,
    PestDiseaseRecord,
    ProductListing,
    StandingCropListing,
)
from app.services.static_departments_service import STATIC_DEPARTMENTS


# Multilingual 22-language agricultural keyword mapper so voice/text search in any regional language
# resolves cleanly to canonical agricultural topics.
MULTILINGUAL_SEARCH_SYNONYMS: dict[str, list[str]] = {
    "paddy": ["వరి", "धान", "चावल", "நெல்", "ಭತ್ತ", "भात", "ধান", "ડાંગર", "ਝੋਨਾ", "നെല്ല്", "ଧାନ", "چاول", "دھان", "rice", "paddy"],
    "sugarcane": ["చెరకు", "गन्ना", "கரும்பு", "ಕಬ್ಬು", "ऊस", "আখ", "શેરડી", "ਗੰਨਾ", "കரும்பு", "ଆଖୁ", "گنا", "sugarcane", "cane"],
    "cotton": ["పత్తి", "कपास", "பருத்தி", "ಹತ್ತಿ", "कापूस", "তুলা", "કપાસ", "ਨਰਮਾ", "പരുത്തി", "کپاس", "cotton"],
    "tomato": ["టమాటా", "టమాటో", "टमाटर", "தக்காளி", "ಟೊಮೆಟೊ", "टोमॅटो", "টমেটো", "ટામેટા", "ٹماٹر", "tomato"],
    "seeds": ["విత్తనాలు", "విత్తనం", "बीज", "விதை", "ಬೀಜ", "बियाणे", "বীজ", "બિજ", "ਬੀਜ", "വിത്ത്", "ବିହନ", "بیج", "seed", "seeds"],
    "fertilizer": ["ఎరువు", "ఎరువులు", "खाद", "उर्वरक", "உரம்", "ಗೊಬ್ಬರ", "खत", "সার", "ખાતર", "کھاد", "fertilizer", "urea", "npk"],
    "pesticide": ["పురుగుమందు", "కీటనాశని", "कीटनाशक", "பூச்சிக்கொல்லி", "ಕೀಟನಾಶಕ", "कीटकनाशक", "کیڑے مار", "pesticide", "spray"],
    "weather": ["వాతావరణం", "వర్షం", "मौसम", "बारिश", "வானிலை", "ಮಳೆ", "हवामान", "আবহাওয়া", "વરસાદ", "موسم", "بارش", "weather", "rain"],
    "scheme": ["పథకం", "పథకాలు", "योजना", "திட்டம்", "ಯೋಜನೆ", "योजना", "প্রকল্প", "اسکیم", "scheme", "pm-kisan", "kcc"],
    "tur_pulses": ["కందులు", "పప్పు", "अरहर", "दाल", "तुअर", "பயறு", "ತೊಗರಿ", "तूर", "ڈال", "pulses", "dal"],
}


def normalize_multilingual_query(query: str) -> str:
    raw = query.strip().lower()
    expanded = [raw]
    for canonical, terms in MULTILINGUAL_SEARCH_SYNONYMS.items():
        if any(t in raw for t in terms):
            expanded.append(canonical)
    return " ".join(expanded)


def unified_search(db: Session, query: str, lang: str = "en", user_id: str | None = None) -> dict[str, Any]:
    """
    Search optimization across crops (including all 22 regional languages), seeds & static departments,
    diseases & pesticides, doctor blogs, government schemes, and marketplace listings.
    Never leaks private farmer communities to non-members.
    """
    q_raw = query.strip().lower()
    if not q_raw:
        return {"query": query, "total_hits": 0, "results": {}}

    tokens = set(normalize_multilingual_query(q_raw).split())

    def _matches(haystack: str) -> bool:
        h = haystack.lower()
        return q_raw in h or any(tok in h for tok in tokens if len(tok) > 1)

    crops_hits = []
    for c in db.query(Crop).all():
        local_vals = " ".join((c.local_names or {}).values()).lower()
        hay = f"{c.slug} {c.common_name} {c.category} {local_vals}".lower()
        if _matches(hay):
            crops_hits.append(
                {
                    "slug": c.slug,
                    "title": c.common_name,
                    "local_name": (c.local_names or {}).get(lang),
                    "category": c.category,
                    "image_url": _crop_image(c.slug),
                    "sector": "static_info",
                }
            )

    dept_hits = []
    for d in STATIC_DEPARTMENTS:
        blob = f"{d['department_name']} {d['summary']} {' '.join(d.get('key_rules', []))} {str(d.get('seed_types', ''))}".lower()
        if _matches(blob):
            dept_hits.append(
                {
                    "id": d["id"],
                    "title": d["department_name"],
                    "summary": d["summary"],
                    "image_url": d["image_url"],
                    "sector": "static_info",
                }
            )

    disease_hits = []
    for p in db.query(PestDiseaseRecord).all():
        blob = f"{p.crop_slug} {p.name} {p.causes} {' '.join(p.visual_symptoms)}".lower()
        if _matches(blob):
            disease_hits.append(
                {
                    "id": p.id,
                    "crop": p.crop_slug,
                    "title": p.name,
                    "image_url": "/static/images/disease_leaf_blast.jpg",
                    "sector": "crop_doctor",
                }
            )

    blog_hits = []
    for b in db.query(DoctorBlog).all():
        blob = f"{b.title} {b.category} {b.crop_slug} {b.summary} {b.content}".lower()
        if _matches(blob):
            blog_hits.append(
                {
                    "id": b.id,
                    "title": b.title,
                    "summary": b.summary,
                    "author": b.author_name,
                    "image_url": "/static/images/agri_doctor.svg",
                    "sector": "doctor_blogs",
                }
            )

    scheme_hits = []
    for s in db.query(GovernmentScheme).all():
        blob = f"{s.scheme_code} {s.scheme_name} {s.benefits_summary} {s.state_applicability}".lower()
        if _matches(blob):
            scheme_hits.append(
                {
                    "scheme_code": s.scheme_code,
                    "title": s.scheme_name,
                    "benefits_summary": s.benefits_summary,
                    "image_url": "/static/images/govt_schemes.svg",
                    "sector": "schemes",
                }
            )

    market_hits = []
    for l in db.query(ProductListing).filter(ProductListing.status.in_(["active", "partially_sold"])).all():
        if _matches(f"{l.crop_name} {l.district} {l.state}"):
            market_hits.append(
                {
                    "id": l.id,
                    "title": f"{l.crop_name.title()} • {l.district}",
                    "price_per_kg": l.asking_price_per_kg,
                    "quantity_kg": l.available_quantity_kg,
                    "image_url": _crop_image(l.crop_name),
                    "sector": "buy_produce",
                }
            )

    standing_hits = []
    for st in db.query(StandingCropListing).all():
        if _matches(f"{st.crop_name} {st.crop_variety or ''} {st.district} {st.state}"):
            standing_hits.append(
                {
                    "id": st.id,
                    "title": f"Standing {st.crop_name.title()} ({st.cultivated_acreage} acres • {st.district})",
                    "expected_price_per_tonne": st.expected_price_per_tonne,
                    "image_url": "/static/images/crop_sugarcane.jpg",
                    "sector": "sell_produce",
                }
            )

    # Privacy rule: Search NEVER reveals private communities to non-members
    from app.models.orm import CommunityMember
    member_cids = (
        {m.community_id for m in db.query(CommunityMember).filter(CommunityMember.user_id == user_id).all()}
        if user_id
        else set()
    )
    comm_hits = []
    for g in db.query(FarmerCommunity).all():
        if g.is_private and g.id not in member_cids:
            continue
        if _matches(f"{g.name} {g.district} {g.state} {g.community_focus} {' '.join(g.primary_crops or [])}"):
            comm_hits.append(
                {
                    "id": g.id,
                    "title": g.name,
                    "focus": g.community_focus,
                    "location": f"{g.district}, {g.state}",
                    "image_url": "/static/images/farmer_community.svg",
                    "sector": "community",
                }
            )

    results = {
        "crops": crops_hits,
        "static_departments_and_seeds": dept_hits,
        "diseases_and_pests": disease_hits,
        "doctor_blogs": blog_hits,
        "government_schemes": scheme_hits,
        "marketplace_listings": market_hits,
        "standing_crops": standing_hits,
        "communities": comm_hits,
    }
    total = sum(len(v) for v in results.values())
    return {"query": query, "normalized": normalize_multilingual_query(q_raw), "language": lang, "total_hits": total, "results": results}


def _crop_image(crop_name: str) -> str:
    c = crop_name.lower()
    if "sugar" in c:
        return "/static/images/crop_sugarcane.jpg"
    if "paddy" in c or "rice" in c:
        return "/static/images/crop_paddy.jpg"
    if "seed" in c:
        return "/static/images/seeds_guide.jpg"
    return "/static/images/marketplace_produce.jpg"
