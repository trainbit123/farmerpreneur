# FARPRENEUR API Documentation

Interactive OpenAPI/Swagger documentation is served automatically at `/docs` and `/redoc` when the FastAPI server is running.

## Required Backend Functions Mapping

| Required Service Function | Service Module | HTTP Endpoint |
| --- | --- | --- |
| `get_crop_information(crop, state, district)` | `app/services/crop_service.py` | `GET /api/v1/intelligence/crops/{crop}` |
| `recommend_crop(soil_type, location, season, irrigation)` | `app/services/crop_service.py` | `GET /api/v1/intelligence/recommend-crop` |
| `identify_crop_disease(image, crop, symptoms)` | `app/services/crop_doctor_service.py` | `POST /api/v1/intelligence/crop-doctor/diagnose` |
| `suggest_pest_management(crop, pest, location)` | `app/services/crop_doctor_service.py` | `GET /api/v1/intelligence/crop-doctor/pesticide-ipm` |
| `get_weather_forecast(location)` | `app/services/weather_service.py` | `GET /api/v1/intelligence/weather/forecast` |
| `get_cached_weather(location)` | `app/services/weather_service.py` | `GET /api/v1/intelligence/weather/cached` |
| `get_market_prices(crop, district, market, date)` | `app/services/market_rag_service.py` | `GET /api/v1/intelligence/market-prices` |
| `suggest_fair_d2c_price(crop, state, district, quantity_kg)` | `app/services/market_rag_service.py` | `GET /api/v1/intelligence/suggest-d2c-price` |
| `create_harvest_listing(farmer_id, crop, quantity, quality, price)` | `app/services/marketplace_service.py` | `POST /api/v1/marketplace/harvest-listings` |
| `create_standing_crop_listing(farmer_id, crop, acreage, expected_yield, harvest_date)` | `app/services/standing_crop_service.py` | `POST /api/v1/marketplace/standing-crops` |
| `find_procurement_buyers(location, crop, buyer_type)` | `app/services/standing_crop_service.py` | `GET /api/v1/marketplace/procurement-buyers` |
| `submit_procurement_bid(buyer_id, listing_id, offer)` | `app/services/standing_crop_service.py` | `POST /api/v1/marketplace/standing-crops/bids` |
| `compare_crop_contracts(listing_id)` | `app/services/standing_crop_service.py` | `GET /api/v1/marketplace/standing-crops/{listing_id}/compare-contracts` |
| `match_farmer_community(village, district, state, crop)` | `app/services/community_fpo_service.py` | `GET /api/v1/community/match` |
| `create_pooled_produce_lot(group_id, crop, quantity)` | `app/services/community_fpo_service.py` | `POST /api/v1/community/pooled-lots` |
| `calculate_farmer_profit(farmer_id, crop_cycle_id)` | `app/services/farm_business_service.py` | `GET /api/v1/business/profit/{farmer_id}` |
| `get_government_schemes(state, farmer_category)` | `app/services/schemes_export_service.py` | `GET /api/v1/business/schemes` |
| `translate_community_message(message, source_language, target_language)` | `app/services/community_fpo_service.py` | `POST /api/v1/community/translate` |
| `synchronize_offline_data(device_id, changes)` | `app/services/sync_service.py` | `POST /api/v1/sync/offline-batch` |
