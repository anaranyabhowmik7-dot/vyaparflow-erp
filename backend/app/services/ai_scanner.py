import base64
import json
import re
import urllib.request
from app.core.config import settings


def parse_agency_bill_bytes(
    file_bytes: bytes | None,
    filename: str = "agency_bill.jpg",
    preset: str = "itc",
) -> dict:
    if settings.GEMINI_API_KEY and file_bytes:
        try:
            mime_type = "application/pdf" if filename.lower().endswith(".pdf") else "image/jpeg"
            req_body = json.dumps(
                {
                    "contents": [
                        {
                            "parts": [
                                {"inline_data": {"mime_type": mime_type, "data": base64.b64encode(file_bytes).decode()}},
                                {
                                    "text": (
                                        "Extract Indian wholesale purchase invoice data as strict JSON with keys: "
                                        "agency_name (string), agency_gstin (string), agency_upi_id (string), "
                                        "invoice_number (string), items (list of objects with "
                                        "sku, name, hsn_code, gst_rate, base_unit, pack_unit, qty_packs, units_per_pack, purchase_price_per_unit)."
                                    )
                                },
                            ]
                        }
                    ],
                    "generationConfig": {"responseMimeType": "application/json"},
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={settings.GEMINI_API_KEY}",
                data=req_body,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
                text = raw["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(text)
                parsed["source"] = "gemini_vision"
                return parsed
        except Exception as exc:
            fallback = _empty_bill_payload(filename)
            fallback["note"] = f"Live Gemini OCR skipped ({exc}); enter details manually."
            return fallback

    return _empty_bill_payload(filename)


def _empty_bill_payload(filename: str) -> dict:
    return {
        "source": "manual_bill_entry",
        "filename": filename,
        "agency_name": "",
        "agency_gstin": "",
        "agency_upi_id": "",
        "invoice_number": "",
        "items": [
            {
                "sku": "",
                "name": "",
                "hsn_code": "1512",
                "gst_rate": 5.0,
                "base_unit": "kg",
                "pack_unit": "bag",
                "qty_packs": 1,
                "units_per_pack": 25,
                "purchase_price_per_unit": 0.0,
            }
        ],
    }


def parse_voice_order_text(transcript: str, products: list, customers: list) -> dict:
    lower = transcript.lower()

    matched_customer = None
    for cust in customers:
        first_word = cust.name.lower().split()[0]
        if cust.name.lower() in lower or first_word in lower:
            matched_customer = cust
            break

    matched_items = []
    for prod in products:
        tokens = [w for w in prod.name.lower().split() if len(w) > 2]
        if any(tok in lower for tok in tokens[:3]):
            qty = 1.0
            for tok in tokens[:3]:
                m = re.search(
                    rf"(\d+(?:\.\d+)?)\s*(?:kg|kilo|litre|liter|l|ml|g|gram|carton|cartons|peti|box|boxes|bundle|bundles|sack|sacks|bag|bags|pack|packs|pcs|piece)?\s*(?:\w+\s+){{0,2}}{re.escape(tok)}",
                    lower,
                )
                if m:
                    qty = float(m.group(1))
                    break
            unit_type = (
                "base"
                if any(u in lower for u in ("kg", "kilo", "litre", "liter", "ml", "gram", "pcs", "piece", "loose"))
                else "pack"
            )
            matched_items.append(
                {
                    "product_id": prod.id,
                    "product_name": prod.name,
                    "qty": qty,
                    "unit_type": unit_type,
                    "unit_price": prod.wholesale_price,
                }
            )

    is_credit = any(w in lower for w in ("udhaar", "udhar", "credit", "baaki", "later", "days"))

    return {
        "transcript": transcript,
        "party_id": matched_customer.id if matched_customer else (customers[0].id if customers else None),
        "party_name": matched_customer.name if matched_customer else None,
        "is_credit": is_credit,
        "items": matched_items,
    }
