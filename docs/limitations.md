# RaastaVaani — Honest Limitations & Scope Boundaries

## Explicitly Simulated in Round 2
1. **No Live GSTN / GSP Integration:** All E-Way Bill lookups, Part-B vehicle updates, and validity extension eligibility checks run locally against synthetic `demo_ewb_records` and versioned rule `CGST_RULE_138_10_SIM_V1.0`. Every API response, UI banner, and PDF report explicitly states `SIMULATED — NOT SUBMITTED TO GSTN`.
2. **External Voice Credentials:** Live server-side BHASHINI ASR/TTS requires registering credentials (`BHASHINI_API_KEY`, `BHASHINI_USER_ID`, `BHASHINI_BASE_URL`). Without them, RaastaVaani transparently falls back to Browser Web Speech API and explicitly labeled Demo Mode.
3. **No Live GPS / FASTag / Roadside Dispatch:** Location and remaining distance are captured through driver conversation rather than live vehicle telematics.
4. **Prototype Identity:** Uses lightweight demo session IDs rather than full production RBAC/OTP authentication.
5. **Engineering Confidence Thresholds:** The `0.90` / `0.65` thresholds are configurable engineering guardrails, not claims of field-measured ASR accuracy inside moving highway cabs.
