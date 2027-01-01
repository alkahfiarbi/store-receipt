#!/usr/bin/env python3
"""StoreReceipt — photo of an Indonesian warung receipt in, tidy table +
WhatsApp reorder list out. Vision by QVAC VisionPsy2 (local, via llama.cpp);
arithmetic is checked deterministically in code, never trusted to the model.
Uncertain readings are flagged "cek lagi" instead of being guessed.
"""
import argparse
import base64
import json
import mimetypes
import os
import re
import sys
import time
import urllib.request

from receipt_core import (format_table, format_wa_reorder, normalize_items,
                          parse_price, repair_single_price,
                          rescale_if_needed, validate)

LLAMA_URL = os.environ.get("STORE_RECEIPT_LLAMA_URL", "http://127.0.0.1:8899")

PROMPT = """Read this Indonesian warung receipt / handwritten nota.
Output ONLY JSON, no markdown fences, in exactly this shape:
{"shop": "...", "items": [{"name": "...", "qty": 1, "unit_price": "72.000", "line_total": "72.000", "uncertain": false}], "total": "323.500"}
Rules:
- Copy every price EXACTLY as printed, as a JSON string: "72.000", "17.500", "30rb". Never write prices as JSON numbers, never round, never calculate.
- qty is how many were bought (a plain number).
- If a line shows only ONE price (common on handwritten nota, e.g. "3 telur 84rb"), that price is the line_total: set qty from the line (3), line_total to that price ("84rb"), and unit_price to null.
- Set "uncertain": true for any item whose name or price you cannot read clearly.
- Never guess an unreadable price: use null for that value and set "uncertain": true.
- "total" is the printed TOTAL copied exactly as a string, else null."""


def extract_json(text):
    """Pull the first JSON object out of a model reply, fences or not."""
    text = re.sub(r"```(?:json)?", "", text)
    start = text.find("{")
    if start < 0:
        raise ValueError("model reply contains no JSON object")
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start:i + 1])
    raise ValueError("model reply JSON is truncated")


def read_receipt(image_path, url=LLAMA_URL, timeout=600):
    mime = mimetypes.guess_type(image_path)[0] or "image/png"
    with open(image_path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode()
    body = {
        "model": "visionpsy2",
        "temperature": 0,
        "max_tokens": 800,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url",
             "image_url": {"url": f"data:{mime};base64,{b64}"}},
        ]}],
    }
    req = urllib.request.Request(
        url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.load(resp)
    raw = data["choices"][0]["message"]["content"]
    parsed = extract_json(raw)
    items = normalize_items(parsed.get("items") or [])
    stated_total = parse_price(parsed.get("total"))
    items, rescaled = rescale_if_needed(items, stated_total)
    items, repair_notes = repair_single_price(items, stated_total)
    check = validate(items, stated_total)
    check["warnings"] = repair_notes + [
        w for w in check["warnings"]
        if not any(w.startswith(n.split(":")[0]) and "bacaan ragu" in w
                   for n in repair_notes)]
    if rescaled:
        check["warnings"].append(
            "Harga terbaca dalam ribuan, diskalakan x1000 agar cocok "
            "dengan total struk — cek lagi.")
    return {
        "shop": parsed.get("shop") or "Warung",
        "items": items,
        "stated_total": stated_total,
        "computed_total": check["computed_total"],
        "matches": check["matches"],
        "warnings": check["warnings"],
        "raw_model_reply": raw,
        "elapsed_s": round(time.time() - t0, 1),
        "usage": data.get("usage"),
    }


def render(result):
    out = [format_table(result["shop"], result["items"],
                        result["computed_total"])]
    if result["stated_total"] is not None:
        out.append(f"Total di struk: Rp{result['stated_total']:,}"
                   .replace(",", "."))
    if result["matches"] is True:
        out.append("✅ Hitungan cocok dengan total struk.")
    elif result["matches"] is False:
        out.append("⚠️ Hitungan TIDAK cocok dengan total struk — cek lagi.")
    for w in result["warnings"]:
        out.append(f"⚠️ {w}")
    out.append("")
    out.append(format_wa_reorder(result["shop"], result["items"]))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="StoreReceipt receipt reader")
    ap.add_argument("image", help="receipt photo (png/jpg)")
    ap.add_argument("--json", action="store_true", help="print JSON result")
    ap.add_argument("--url", default=LLAMA_URL, help="llama-server base URL")
    args = ap.parse_args(argv)
    result = read_receipt(args.image, url=args.url)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(render(result))
        print(f"\n(dibaca VisionPsy2 lokal dalam {result['elapsed_s']} detik)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
