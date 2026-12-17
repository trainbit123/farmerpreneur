from datetime import date, datetime, timezone
from typing import Any
from sqlalchemy.orm import Session

from app.core.cache import cache
from app.models.orm import WeatherRecord
from app.services.community_fpo_service import translate_community_message
from app.services.providers_gateway import fetch_open_meteo_live


def _generate_farmer_advisories(
    rain_prob: float,
    rainfall_mm: float,
    wind_kmph: float,
    temp_max_c: float,
) -> list[dict[str, str]]:
    advisories: list[dict[str, str]] = []
    if rain_prob >= 50 or rainfall_mm >= 10:
        advisories.append(
            {
                "level": "warning",
                "title": "Rain Expected",
                "message": "Consider postponing pesticide spraying and urea top-dressing; rainwater washes inputs away.",
            }
        )
    if rainfall_mm >= 50:
        advisories.append(
            {
                "level": "severe",
                "title": "Heavy Rainfall Warning",
                "message": "Check drainage arrangements and open field bund outlets to prevent waterlogging.",
            }
        )
    if wind_kmph >= 18:
        advisories.append(
            {
                "level": "caution",
                "title": "Strong Winds Expected",
                "message": "Avoid spraying during unsafe wind conditions to prevent chemical drift.",
            }
        )
    if temp_max_c >= 40:
        advisories.append(
            {
                "level": "severe",
                "title": "High Temperature / Heatwave Alert",
                "message": "Check crop water requirements; irrigate early morning or late evening.",
            }
        )
    if not advisories:
        advisories.append(
            {
                "level": "normal",
                "title": "Favorable Field Conditions",
                "message": "Suitable window for routine intercultural operations, harvesting, and sun drying.",
            }
        )
    return advisories


def get_weather_forecast(db: Session, location: str, language: str = "en") -> dict[str, Any]:
    """
    Fetch weather forecast prioritizing Open-Meteo live data when enabled/online,
    falling back to SQLite cached forecasts with explicit offline/freshness labeling
    and regional-language farmer advisories.
    """
    loc = location.strip()
    live_data = fetch_open_meteo_live(loc)
    if live_data and "daily" in live_data:
        d = live_data["daily"]
        days = []
        for idx, dt_str in enumerate(d.get("time", [])):
            tmin = float(d["temperature_min_c"][idx]) if "temperature_min_c" in d else float(d["temperature_2m_min"][idx])
            tmax = float(d["temperature_2m_max"][idx])
            rmm = float(d["precipitation_sum"][idx])
            rprob = float(d["precipitation_probability_max"][idx])
            wind = float(d["wind_speed_10m_max"][idx])
            adv = _generate_farmer_advisories(rprob, rmm, wind, tmax)
            if language != "en":
                for item in adv:
                    item["localized_message"] = translate_community_message(db, item["message"], "en", language)["translated_text"]
            days.append(
                {
                    "date": dt_str,
                    "temp_min_c": tmin,
                    "temp_max_c": tmax,
                    "humidity_pct": None,
                    "rain_probability_pct": rprob,
                    "rainfall_mm": rmm,
                    "wind_speed_kmph": wind,
                    "extreme_alert": adv[0]["title"] if adv and adv[0]["level"] in {"warning", "severe"} else None,
                    "farmer_advisories": adv,
                }
            )
        if days:
            return {
                "location": loc,
                "source": "Open-Meteo Live Weather API",
                "is_live": True,
                "is_cached_data": False,
                "freshness_label": "LIVE Open-Meteo Forecast",
                "image_url": "/static/images/weather_advisory.svg",
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "current_summary": days[0],
                "forecast_days": days,
            }

    cache_key = f"weather:{loc.lower()}:{language}"
    cached_hit = cache.get_json(cache_key)
    if cached_hit:
        return cached_hit

    records = (
        db.query(WeatherRecord)
        .filter(
            (WeatherRecord.district.ilike(f"%{loc}%")) | (WeatherRecord.state.ilike(f"%{loc}%"))
        )
        .order_by(WeatherRecord.forecast_date.asc())
        .all()
    )

    if not records:
        return get_cached_weather(db, location=loc, language=language)

    daily = []
    for rec in records:
        advisories = rec.farmer_advisories or _generate_farmer_advisories(
            rec.rain_probability_pct or 0,
            rec.rainfall_mm or 0,
            rec.wind_speed_kmph or 0,
            rec.temperature_max_c or 30,
        )
        if language != "en":
            for item in advisories:
                item["localized_message"] = translate_community_message(db, item["message"], "en", language)["translated_text"]
        daily.append(
            {
                "date": str(rec.forecast_date),
                "temp_min_c": rec.temperature_min_c,
                "temp_max_c": rec.temperature_max_c,
                "humidity_pct": rec.humidity_pct,
                "rain_probability_pct": rec.rain_probability_pct,
                "rainfall_mm": rec.rainfall_mm,
                "wind_speed_kmph": rec.wind_speed_kmph,
                "extreme_alert": rec.extreme_alert,
                "farmer_advisories": advisories,
            }
        )

    first = records[0]
    response = {
        "location": f"{first.district}, {first.state}",
        "source": first.source_name,
        "is_live": not first.is_cached_data,
        "is_cached_data": first.is_cached_data,
        "freshness_label": (
            "Cached / Offline Reference Forecast (Verify with live Open-Meteo / IMD bulletin when online)"
            if first.is_cached_data
            else "Synchronized Meteorological Forecast"
        ),
        "image_url": "/static/images/weather_advisory.svg",
        "fetched_at": first.fetched_at.isoformat() if first.fetched_at else datetime.now(timezone.utc).isoformat(),
        "current_summary": daily[0],
        "forecast_days": daily,
    }
    cache.set_json(cache_key, response, ttl_seconds=600)
    return response


def get_cached_weather(db: Session, location: str, language: str = "en") -> dict[str, Any]:
    """Explicitly return cached/offline weather records with stale/offline labeling."""
    loc = location.strip()
    records = (
        db.query(WeatherRecord)
        .filter(
            (WeatherRecord.district.ilike(f"%{loc}%")) | (WeatherRecord.state.ilike(f"%{loc}%"))
        )
        .order_by(WeatherRecord.forecast_date.asc())
        .all()
    )
    if not records:
        records = db.query(WeatherRecord).order_by(WeatherRecord.forecast_date.asc()).limit(3).all()

    if not records:
        return {
            "location": loc,
            "source": "Offline Seasonal Guidance",
            "is_live": False,
            "is_cached_data": True,
            "freshness_label": "No cached forecast available for this district; showing seasonal guidance only.",
            "fetched_at": str(date.today()),
            "current_summary": None,
            "forecast_days": [],
        }

    first = records[0]
    days = [
        {
            "date": str(r.forecast_date),
            "temp_min_c": r.temperature_min_c,
            "temp_max_c": r.temperature_max_c,
            "humidity_pct": r.humidity_pct,
            "rain_probability_pct": r.rain_probability_pct,
            "rainfall_mm": r.rainfall_mm,
            "wind_speed_kmph": r.wind_speed_kmph,
            "extreme_alert": r.extreme_alert,
            "farmer_advisories": r.farmer_advisories
            or _generate_farmer_advisories(
                r.rain_probability_pct or 0,
                r.rainfall_mm or 0,
                r.wind_speed_kmph or 0,
                r.temperature_max_c or 30,
            ),
        }
        for r in records
    ]
    return {
        "location": f"{first.district}, {first.state}",
        "source": first.source_name,
        "is_live": False,
        "is_cached_data": True,
        "freshness_label": f"OFFLINE CACHED FORECAST (Last synced: {first.fetched_at.date() if first.fetched_at else first.forecast_date})",
        "fetched_at": first.fetched_at.isoformat() if first.fetched_at else str(first.forecast_date),
        "current_summary": days[0],
        "forecast_days": days,
    }
