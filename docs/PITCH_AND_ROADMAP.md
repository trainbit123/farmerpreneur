# FARPRENEUR – Hackathon Pitch & Future Roadmap

## 1. Problem Statement
Indian small and marginal farmers face four structural bottlenecks:
1. **Fragmented information & low connectivity** in rural areas.
2. **Pre-harvest distress on industrial crops** (e.g., sugarcane farmers cannot safely harvest without a confirmed sugar mill buyer).
3. **Opaque mandi intermediation** that cuts farmer realization while urban consumers pay high retail markups.
4. **Lack of collective bargaining** for smallholders who produce 1–3 quintals individually.

## 2. Solution: FARPRENEUR
**Tagline:** *One Farmer. One Business. A Stronger Farming Community.*

- **Two Distinct Selling Workflows:**
  - *Harvested Produce D2C* with `suggest_fair_d2c_price()` showing transparent farmer extra realization vs. traditional mandi and consumer savings vs. retail.
  - *Standing Crop Advance Contracts* (Sugarcane, Cotton, Tobacco) ranking buyer offers by **true NET realization** after deducting farmer-borne harvesting, transport, and quality deductions—plus buyer verification and dispute protection.
- **Offline-First & Voice-First Across 22 Scheduled Languages:**
  - SQLite Drift local knowledge packs, cached mandi prices/weather clearly labeled with timestamps, offline listing/order drafts with idempotent sync, and honest offline vs. online speech support flags.
- **Digital Farmer Groups & Legal FPO Separation:**
  - Pools small lots (e.g., 5 farmers × 2 quintals = 10 quintals) with automated pro-rata revenue and logistics split, while strictly distinguishing informal groups from legally registered FPOs/Producer Companies.

## 3. Future Development Roadmap
- **Phase A (Live Government Feeds):** Connect authorized Agmarknet/e-NAM APIs, IMD District Agromet Bulletins, and DigiLocker/e-Crop verification (consent-based only).
- **Phase B (On-Device AI & Speech):** Quantized TFLite crop disease vision classifier + Vosk/Whisper-tiny regional offline ASR packs for priority languages.
- **Phase C (Escrow & Logistics):** RBI-compliant UPI escrow settlement, weighbridge IoT slip QR capture, and APEDA Hortinet export lot traceability.
