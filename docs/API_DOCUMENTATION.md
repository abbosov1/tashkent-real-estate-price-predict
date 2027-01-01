# FastAPI REST API Documentation

Base URL (local): `http://127.0.0.1:8000`  
Interactive Swagger UI: `http://127.0.0.1:8000/docs`  
OpenAPI Schema: `http://127.0.0.1:8000/openapi.json`

---

## 1. `GET /health`
Returns service liveness, model availability, and active model version.

```json
{
  "status": "ok",
  "model_available": true,
  "model_version": "1.0.0"
}
```

---

## 2. `GET /districts`
Returns the 12 canonical Tashkent administrative districts accepted by `/predict`.

```json
{
  "count": 12,
  "districts": [
    "Bektemir", "Chilonzor", "Mirabad", "Mirzo Ulugbek", "Olmazor", "Sergeli",
    "Shayxontohur", "Uchtepa", "Yakkasaroy", "Yangihayot", "Yashnobod", "Yunusobod"
  ]
}
```

---

## 3. `GET /model/info`
Returns active model metadata, currently valuated property categories (Apartment only), official CBU USD/UZS rate, validation & locked-test metrics, and conformal calibration coverage.

---

## 4. `POST /predict`
Computes USD and UZS valuation, `$/m²`, 80% & 90% calibrated conformal intervals, reliability assessment, and top 5 local TreeSHAP influencing factors.

### Example Request
```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "area": 75.0,
    "rooms": 3,
    "district": "Chilonzor",
    "floor": 4,
    "total_floors": 9,
    "building_type": "New building",
    "property_type": "Apartment",
    "condition": "Euro / Modern"
  }'
```

### Validation & Error Codes
- `200 OK`: Valid prediction returned.
- `422 Unprocessable Content`: House/Townhouse valuation abstention (no land-lot area or type-specific validation), or domain/schema validation error (e.g., `area < 10`, `floor > total_floors`, unsupported `district`, extra unknown fields, or unpaired coordinates).
- `503 Service Unavailable`: Verified model artifact is missing or failed SHA-256 verification.
- `500 Internal Server Error`: Sanitized generic error payload (zero internal paths exposed).

---

## 5. `POST /predict/batch`
Evaluates `1..100` property dictionaries in a single call, isolating House/Townhouse abstentions and per-record validation failures without aborting valid items. Both routes reject boolean numeric attributes and unexpected property fields; malformed or overflowing numeric values in a batch produce an error for that record only. Valid numeric strings and omitted optional attributes retain their existing behavior. Batch errors for unexpected fields do not repeat the field name or value. Single-route schema errors retain FastAPI's existing `detail` response contract:

```json
{
  "records": [
    {"area": 65.0, "rooms": 2, "district": "Yunusobod", "floor": 5, "total_floors": 9},
    {"area": -5.0, "district": "Invalid"}
  ]
}
```
