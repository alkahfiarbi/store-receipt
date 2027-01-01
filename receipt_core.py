#!/usr/bin/env python3
"""Deterministic layer for StoreReceipt: Indonesian price parsing, item
normalization, arithmetic validation, and text formatting.

The vision model only *reads*; everything numeric is re-checked here.
Uncertain or unreadable values stay flagged instead of being guessed.
Stdlib only.
"""
import re


def parse_price(value):
    """Parse an Indonesian rupiah value to int, or None if unreadable.

    Accepts 72000, "72.000", "Rp72.000", "17.500", "30rb", "30 ribu",
    "1,5jt". Returns None for None, "", "?", or anything unparseable.
    """
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, float) and not value.is_integer():
        # A JSON number like 164.5 is Indonesian "164.500" collapsed by
        # the parser: the dot was a thousand separator, not a decimal.
        return int(round(value * 1000))
    if isinstance(value, (int, float)):
        return int(round(value))
    s = str(value).strip().lower()
    if not s or s in {"?", "-", "null", "none"}:
        return None
    s = s.replace("rp", "").strip()
    mult = 1
    for suffix, factor in (("juta", 1_000_000), ("jt", 1_000_000),
                           ("ribu", 1_000), ("rb", 1_000), ("k", 1_000)):
        if s.endswith(suffix):
            mult = factor
            s = s[: -len(suffix)].strip()
            break
    if mult > 1:
        # "1,5jt" / "1.5rb": comma or dot is a decimal mark here.
        s = s.replace(",", ".")
        try:
            return int(round(float(s) * mult))
        except ValueError:
            return None
    # Plain form: dots are thousand separators, comma is decimal mark.
    s = s.replace(".", "").replace(",", ".")
    if not re.fullmatch(r"\d+(\.\d+)?", s):
        return None
    return int(round(float(s)))


def _parse_qty(value):
    try:
        qty = int(float(str(value).replace(",", ".")))
    except (TypeError, ValueError):
        return 1
    return qty if qty > 0 else 1


def normalize_items(raw_items):
    """Normalize raw model items; derive missing totals when safe."""
    items = []
    for raw in raw_items or []:
        if not isinstance(raw, dict):
            continue
        name = str(raw.get("name") or "?").strip() or "?"
        qty = _parse_qty(raw.get("qty", 1))
        unit = parse_price(raw.get("unit_price"))
        line = parse_price(raw.get("line_total"))
        uncertain = bool(raw.get("uncertain"))
        if line is None and unit is not None:
            line = qty * unit
        if unit == 0:
            unit = None
        if line == 0:
            line = None
        if unit is None and line is not None and qty and line % qty == 0:
            unit = line // qty
        if unit is None or line is None:
            uncertain = True
        items.append({"name": name, "qty": qty, "unit_price": unit,
                      "line_total": line, "uncertain": uncertain})
    return items


def rescale_if_needed(items, stated_total):
    """Safeguard: if the model wrote prices as JSON numbers, Indonesian
    "72.000" collapses to 72. When scaling every price by 1000 makes the
    item sum match the stated total, apply it (and say so via a warning
    added by validate through the returned flag)."""
    if not stated_total:
        return items, False
    computed = sum(it["line_total"] or 0 for it in items)
    if computed and computed != stated_total \
            and abs(computed * 1000 - stated_total) < abs(computed - stated_total):
        for it in items:
            if it["unit_price"] is not None:
                it["unit_price"] *= 1000
            if it["line_total"] is not None:
                it["line_total"] *= 1000
        return items, True
    return items, False


def repair_single_price(items, stated_total):
    """Handwritten nota lines often show ONE price ("3 telur 84rb" = line
    total). If treating one item's unit price as its line total makes the
    sum match the stated total exactly, apply that reading, flag the item
    uncertain, and report the correction. Returns (items, notes)."""
    notes = []
    if not stated_total:
        return items, notes
    computed = sum(it["line_total"] or 0 for it in items)
    if computed == stated_total:
        return items, notes
    for it in items:
        if it["qty"] > 1 and it["unit_price"] and it["line_total"] \
                and it["line_total"] == it["qty"] * it["unit_price"] \
                and computed - (it["qty"] - 1) * it["unit_price"] == stated_total:
            it["line_total"] = it["unit_price"]
            it["unit_price"] = (it["line_total"] // it["qty"]
                                if it["line_total"] % it["qty"] == 0 else None)
            it["uncertain"] = True
            notes.append(
                f"{it['name']}: harga tunggal di nota dianggap total baris "
                f"({_fmt(it['line_total'])}), bukan harga satuan — cek lagi.")
            break
    return items, notes


def validate(items, stated_total):
    """Recompute the total in code and flag every inconsistency."""
    warnings = []
    computed = 0
    for it in items:
        if it["unit_price"] is not None and it["line_total"] is not None:
            if it["qty"] * it["unit_price"] != it["line_total"]:
                warnings.append(
                    f"{it['name']}: {it['qty']} x {_fmt(it['unit_price'])} "
                    f"tidak sama dengan {_fmt(it['line_total'])} — cek lagi.")
        if it["line_total"] is None:
            warnings.append(f"{it['name']}: harga tidak terbaca — cek lagi.")
        else:
            computed += it["line_total"]
        if it["uncertain"] and it["line_total"] is not None:
            warnings.append(f"{it['name']}: bacaan ragu — cek lagi.")
    matches = None
    if stated_total is not None:
        matches = computed == stated_total
        if not matches:
            warnings.append(
                f"Jumlah item {_fmt(computed)} tidak sama dengan total "
                f"struk {_fmt(stated_total)} — cek lagi.")
    return {"computed_total": computed, "stated_total": stated_total,
            "matches": matches, "warnings": warnings}


def _fmt(n):
    if n is None:
        return "?"
    return f"{n:,}".replace(",", ".")


def format_table(shop, items, total):
    """Plain-text receipt table; uncertain rows marked '(?)'."""
    lines = [f"🧾 {shop}", "-" * 44]
    for it in items:
        mark = " (?)" if it["uncertain"] else ""
        lines.append(
            f"{it['name']}{mark}\n"
            f"  {it['qty']} x {_fmt(it['unit_price'])}"
            f"{_fmt(it['line_total']):>24}")
    lines.append("-" * 44)
    lines.append(f"{'TOTAL':<20}{_fmt(total):>24}")
    return "\n".join(lines)


def format_wa_reorder(shop, items):
    """WhatsApp-ready reorder list; uncertain items marked '(cek lagi)'."""
    lines = ["*DAFTAR BELANJA ULANG*", f"({shop})"]
    for it in items:
        mark = " (cek lagi)" if it["uncertain"] else ""
        lines.append(f"- {it['name']} x{it['qty']}{mark}")
    return "\n".join(lines)
