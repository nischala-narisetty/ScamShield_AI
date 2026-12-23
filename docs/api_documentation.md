# ScamShield AI — REST API Documentation

Base URL (local): `http://localhost:8000`  
Interactive OpenAPI / Swagger UI: `http://localhost:8000/docs`

Authenticated endpoints require header:
`Authorization: Bearer <supabase_access_token>`

---

## Endpoints

### `GET /api/health`
Returns service status, ML model availability, model version, metadata, and which optional integrations are configured.

### `POST /api/analyze-message`
Body:
```json
{
  "message": "Mee bank account ivala block avuthundi. OTP enter cheyyandi.",
  "language": "auto",
  "store_history": true
}
```
Returns classification, `risk_level` (`LOW RISK` | `SUSPICIOUS` | `HIGH RISK`), `risk_score` (0–100), `confidence` (null in rule fallback mode), `detected_language`, `scam_category`, `tactics`, `indicators`, `extracted_urls`, `explanation`, `explanation_te`, `recommended_action`, `recommended_action_te`, `model_version`, `analysis_mode`, `saved_to_history`.

### `POST /api/analyze-url`
Body:
```json
{ "url": "https://sbi.co.in.fake-login.com/kyc", "store_history": true }
```
Returns `normalized_url`, `actual_domain`, `subdomain`, `is_https`, `https_note`, `risk_level`, `risk_score`, `reputation_status`, `reputation_provider`, `impersonated_brands`, `indicator_details`, `explanation`, `recommended_action`.

### `POST /api/analyze-combined`
Body:
```json
{
  "message": "Urgent KYC update required",
  "url": "http://hdfc-pan-verify.xyz",
  "language": "auto",
  "store_history": true
}
```
Returns fused `overall_risk`, `overall_score`, `high_risk_warning`, `message_analysis`, `url_analysis`, `evidence_summary`, and bilingual recommendations.

### `POST /api/chat`
Body:
```json
{
  "message": "Naku OTP adigaru, em cheyyali?",
  "language": "auto",
  "mode": "safety",
  "scan_context": null,
  "session_id": null
}
```
`mode`: `"safety"` or `"link"`. Returns `assistant_response`, `response_type` (`"llm"` or `"local-safety-fallback"`), `model_used`, optional `structured_link_report`, and `safety_tips`.

### `GET /api/history` *(Auth required)*
Optional query params: `limit`, `risk_level`, `scan_type`.

### `DELETE /api/history/{scan_id}` *(Auth required)*
Deletes one scan owned by the authenticated user.

### `DELETE /api/history` *(Auth required)*
Clears all scans owned by the authenticated user.

### `GET /api/profile` & `PUT /api/profile` *(Auth required)*
Reads or updates non-sensitive profile & privacy preferences (`store_raw_messages`, `theme`, `preferred_language`, etc.).

### `POST /api/saved-reports` *(Auth required)*
Bookmarks a scan record as a saved report.

### `POST /api/feedback` *(Auth required)*
Submits optional feedback on an analysis result.

### `DELETE /api/account` *(Auth required + `SUPABASE_SERVICE_ROLE_KEY`)*
Permanently deletes the user's Supabase Auth account and cascades all records.
