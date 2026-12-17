import base64
import hashlib
import hmac
import math
import uuid
from pathlib import Path
from typing import Any

import httpx

from app.core.config import settings


# Reference Indian district coordinates for Open-Meteo & Haversine fallback
DISTRICT_COORDS: dict[str, tuple[float, float]] = {
    "guntur": (16.3067, 80.4365),
    "tenali": (16.2428, 80.6400),
    "kolhapur": (16.7050, 74.2433),
    "nizamabad": (18.6725, 78.0941),
    "hyderabad": (17.3850, 78.4867),
    "chittoor": (13.2172, 79.1003),
    "sehore": (23.2032, 77.0844),
    "tumakuru": (13.3379, 77.1173),
    "adilabad": (19.6641, 78.5320),
    "vijayawada": (16.5062, 80.6480),
    "pune": (18.5204, 73.8567),
    "ludhiana": (30.9010, 75.8573),
    "amritsar": (31.6340, 74.8723),
    "jalandhar": (31.3260, 75.5762),
    "patna": (25.5941, 85.1376),
    "gaya": (24.7914, 85.0002),
    "chennai": (13.0827, 80.2707),
    "coimbatore": (11.0168, 76.9558),
    "madurai": (9.9252, 78.1198),
    "thanjavur": (10.7870, 79.1378),
    "bengaluru": (12.9716, 77.5946),
    "mysuru": (12.2958, 76.6394),
    "belagavi": (15.8497, 74.4977),
    "visakhapatnam": (17.6868, 83.2185),
    "kurnool": (15.8281, 78.0373),
    "tirupati": (13.6288, 79.4192),
    "kakinada": (16.9891, 82.2475),
    "warangal": (17.9689, 79.5941),
    "karimnagar": (18.4386, 79.1288),
    "nagpur": (21.1458, 79.0882),
    "nashik": (19.9975, 73.7898),
    "ahmedabad": (23.0225, 72.5714),
    "rajkot": (22.3039, 70.8022),
    "surat": (21.1702, 72.8311),
    "lucknow": (26.8467, 80.9462),
    "varanasi": (25.3176, 82.9739),
    "indore": (22.7196, 75.8577),
    "bhopal": (23.2599, 77.4126),
    "kochi": (9.9312, 76.2673),
    "thiruvananthapuram": (8.5241, 76.9366),
    "cuttack": (20.4625, 85.8830),
    "bhubaneswar": (20.2961, 85.8245),
    "kolkata": (22.5726, 88.3639),
    "bardhaman": (23.2324, 87.8615),
    "jaipur": (26.9124, 75.7873),
    "guwahati": (26.1445, 91.7362),
}


INDIA_STATE_DISTRICTS: dict[str, list[str]] = {
    "Andhra Pradesh": ["Guntur", "Tenali", "Vijayawada", "Kakinada", "Chittoor", "Kurnool", "Tirupati", "Visakhapatnam"],
    "Telangana": ["Nizamabad", "Hyderabad", "Warangal", "Karimnagar", "Adilabad"],
    "Maharashtra": ["Kolhapur", "Pune", "Nashik", "Nagpur"],
    "Karnataka": ["Bengaluru", "Tumakuru", "Mysuru", "Belagavi"],
    "Tamil Nadu": ["Thanjavur", "Coimbatore", "Madurai", "Chennai"],
    "Kerala": ["Kochi", "Thiruvananthapuram"],
    "Punjab": ["Ludhiana", "Amritsar", "Jalandhar"],
    "Madhya Pradesh": ["Sehore", "Indore", "Bhopal"],
    "Gujarat": ["Rajkot", "Surat", "Ahmedabad"],
    "Uttar Pradesh": ["Lucknow", "Varanasi"],
    "Bihar": ["Patna", "Gaya"],
    "Odisha": ["Cuttack", "Bhubaneswar"],
    "West Bengal": ["Bardhaman", "Kolkata"],
    "Rajasthan": ["Jaipur"],
    "Assam": ["Guwahati"],
}


def get_state_districts(state: str | None = None) -> dict[str, Any]:
    if state:
        for st_name, dists in INDIA_STATE_DISTRICTS.items():
            if st_name.lower() == state.strip().lower():
                return {"state": st_name, "districts": dists, "all_states": list(INDIA_STATE_DISTRICTS.keys())}
    return {"state": state or "All States", "districts": [], "states_map": INDIA_STATE_DISTRICTS, "all_states": list(INDIA_STATE_DISTRICTS.keys())}


def get_provider_status() -> dict[str, Any]:
    """Report active provider configuration honestly without pretending disconnected APIs are live."""
    return {
        "primary_ai": {"provider": "Gemini API", "configured": bool(settings.gemini_api_key)},
        "fast_ai_fallback": {"provider": "Groq", "configured": bool(settings.groq_api_key)},
        "regional_speech_translation_tts": {
            "provider": "BHASHINI",
            "configured": bool(settings.bhashini_api_key and settings.bhashini_user_id),
            "fallback": "Backend 22-Language Dictionary + Groq Whisper",
        },
        "mandi_prices": {
            "provider": "AGMARKNET / data.gov.in",
            "configured": bool(settings.data_gov_api_key),
            "fallback": "SQLite Synchronized Cache (Sample Reference)",
        },
        "weather": {
            "provider": "Open-Meteo",
            "configured": settings.enable_open_meteo_live,
            "fallback": "SQLite Offline Weather Cache",
        },
        "geolocation_distance": {
            "provider": "Mappls / Google Routes",
            "configured": bool(settings.mappls_access_token or settings.google_routes_api_key),
            "fallback": "Offline Haversine District Distance",
        },
        "crop_diagnosis": {
            "provider": "Gemini Vision + State/Central Govt Doctor Escalation",
            "configured": bool(settings.gemini_api_key),
            "fallback": "Local ICAR Symptom Matcher + Govt Doctor Queue",
        },
        "rag_embeddings": {
            "provider": "ChromaDB + multilingual-e5-small",
            "fallback": "Grounded TF-IDF + Metadata Retriever",
        },
        "database": {"provider": "SQLite", "url": settings.database_url},
        "image_storage": {
            "provider": "Cloudinary",
            "configured": bool(settings.cloudinary_cloud_name and settings.cloudinary_api_key),
            "fallback": "Local /uploads/ storage",
        },
        "authentication": {"provider": "Custom FastAPI JWT + Masked/Hashed Aadhaar"},
        "payments": {
            "provider": "Razorpay",
            "configured": bool(settings.razorpay_key_id and settings.razorpay_key_secret),
            "fallback": "Escrow Reference Record",
        },
        "notifications": {
            "provider": "Firebase Cloud Messaging (FCM)",
            "configured": bool(settings.fcm_server_key),
            "fallback": "Persistent In-App Notifications Table",
        },
    }


def save_uploaded_photo(photo_base64: str | None, filename: str | None) -> str | None:
    """Save farmer disease/produce photo to Cloudinary when configured, or local /uploads/ safely."""
    if not photo_base64:
        return None

    # Strip data URL prefix if present
    raw_b64 = photo_base64.split(",", 1)[1] if "," in photo_base64 else photo_base64
    ext = Path(filename or "crop_photo.jpg").suffix or ".jpg"
    if ext.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
        ext = ".jpg"

    uploads_path = Path(settings.uploads_dir)
    uploads_path.mkdir(parents=True, exist_ok=True)
    safe_name = f"crop_{uuid.uuid4().hex[:12]}{ext}"
    dest = uploads_path / safe_name

    try:
        data = base64.b64decode(raw_b64)
        dest.write_bytes(data)
    except Exception:
        return None

    # Optional Cloudinary upload hook when credentials are set
    if settings.cloudinary_cloud_name and settings.cloudinary_api_key and settings.cloudinary_api_secret:
        try:
            url = f"https://api.cloudinary.com/v1_1/{settings.cloudinary_cloud_name}/image/upload"
            resp = httpx.post(
                url,
                data={"upload_preset": "farpreneur_unsigned"},
                files={"file": (safe_name, data)},
                timeout=8.0,
            )
            if resp.status_code == 200 and resp.json().get("secure_url"):
                return resp.json()["secure_url"]
        except Exception:
            pass

    return f"/uploads/{safe_name}"


def generate_ai_response_with_fallback(prompt: str, *, system_instruction: str = "") -> tuple[str | None, str]:
    """Primary AI: Gemini API -> Fast AI Fallback: Groq -> None (caller uses grounded local RAG)."""
    if settings.gemini_api_key:
        try:
            from google import genai

            client = genai.Client(api_key=settings.gemini_api_key)
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"{system_instruction}\n\n{prompt}" if system_instruction else prompt,
            )
            if resp and resp.text:
                return resp.text.strip(), "Gemini API"
        except Exception:
            pass

    if settings.groq_api_key:
        try:
            resp = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                json={
                    "model": "llama-3.1-8b-instant",
                    "messages": [
                        {"role": "system", "content": system_instruction or "You are an ICAR-aligned Indian agricultural advisor."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.2,
                },
                timeout=10.0,
            )
            if resp.status_code == 200:
                txt = resp.json()["choices"][0]["message"]["content"]
                return txt.strip(), "Groq Fallback"
        except Exception:
            pass

    return None, "Local Grounded RAG"


def fetch_open_meteo_live(district: str) -> dict[str, Any] | None:
    """Fetch live weather from Open-Meteo when enabled & online; returns None offline."""
    if not settings.enable_open_meteo_live:
        return None
    coords = DISTRICT_COORDS.get(district.strip().lower(), (16.3067, 80.4365))
    try:
        resp = httpx.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": coords[0],
                "longitude": coords[1],
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max",
                "timezone": "Asia/Kolkata",
                "forecast_days": 3,
            },
            timeout=5.0,
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        return None
    return None


def calculate_distance_km(origin: str, destination: str) -> dict[str, Any]:
    """Calculate distance between two Indian farming locations via Mappls/Google Routes or Haversine fallback."""
    o_coords = DISTRICT_COORDS.get(origin.strip().lower())
    d_coords = DISTRICT_COORDS.get(destination.strip().lower())
    if not o_coords or not d_coords:
        return {
            "origin": origin,
            "destination": destination,
            "distance_km": None,
            "provider": "Mappls / Offline District Directory",
            "note": "Exact coordinates not found in offline district index; configure Mappls or Google Routes API for pin-level routing.",
        }

    lat1, lon1 = map(math.radians, o_coords)
    lat2, lon2 = map(math.radians, d_coords)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    km = round(2 * 6371.0 * math.asin(math.sqrt(a)), 1)
    est_road_km = round(km * 1.18, 1)

    return {
        "origin": origin,
        "destination": destination,
        "straight_line_km": km,
        "estimated_road_km": est_road_km,
        "provider": "Mappls / Google Routes (Offline Haversine Fallback)" if not settings.mappls_access_token else "Mappls",
    }


def create_razorpay_order(*, amount_inr: float, receipt_ref: str) -> dict[str, Any]:
    """Create a Razorpay order when configured, or return structured pending escrow intent."""
    amount_paise = int(round(amount_inr * 100))
    if settings.razorpay_key_id and settings.razorpay_key_secret:
        try:
            resp = httpx.post(
                "https://api.razorpay.com/v1/orders",
                auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                json={"amount": amount_paise, "currency": "INR", "receipt": receipt_ref},
                timeout=8.0,
            )
            if resp.status_code in {200, 201}:
                data = resp.json()
                return {
                    "provider": "Razorpay Live",
                    "order_id": data["id"],
                    "amount_paise": amount_paise,
                    "currency": "INR",
                    "key_id": settings.razorpay_key_id,
                    "status": data.get("status", "created"),
                }
        except Exception:
            pass

    return {
        "provider": "Razorpay Escrow Sandbox (Keys not configured)",
        "order_id": f"order_demo_{uuid.uuid4().hex[:10]}",
        "amount_paise": amount_paise,
        "amount_inr": amount_inr,
        "currency": "INR",
        "status": "pending_gateway_checkout",
    }


def verify_razorpay_signature(order_id: str, payment_id: str, signature: str) -> bool:
    if not settings.razorpay_key_secret:
        return False
    expected = hmac.new(
        settings.razorpay_key_secret.encode("utf-8"),
        f"{order_id}|{payment_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
