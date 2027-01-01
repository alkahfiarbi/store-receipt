#!/usr/bin/env python3
"""Generate synthetic Indonesian warung receipt images for StoreReceipt demos/tests.
All data is fictional. No real receipts, no personal data."""
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
SERIF_BI = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"


def rp(n):
    return f"{n:,}".replace(",", ".")


def printed_receipt(path):
    items = [
        ("Beras Premium 5kg", 1, 72000),
        ("Minyak Goreng 2L", 2, 42000),
        ("Gula Pasir 1kg", 3, 17500),
        ("Telur Ayam 1kg", 2, 28000),
        ("Kopi Bubuk 200g", 1, 24000),
        ("Indomie Goreng", 10, 3500),
    ]
    total = sum(q * p for _, q, p in items)
    W, H = 760, 980
    img = Image.new("RGB", (W, H), (252, 250, 244))
    d = ImageDraw.Draw(img)
    f_title = ImageFont.truetype(MONO_B, 40)
    f = ImageFont.truetype(MONO, 30)
    f_small = ImageFont.truetype(MONO, 26)
    y = 40
    for text, font in [("WARUNG BAROKAH", f_title),
                       ("Jl. Melati No. 12, Bandung", f_small),
                       ("01/01/2027  09:14", f_small)]:
        w = d.textlength(text, font=font)
        d.text(((W - w) / 2, y), text, fill=(20, 20, 20), font=font)
        y += 52
    y += 10
    d.line([(40, y), (W - 40, y)], fill=(20, 20, 20), width=3)
    y += 26
    for name, qty, price in items:
        d.text((40, y), name, fill=(20, 20, 20), font=f)
        y += 42
        left = f"  {qty} x {rp(price)}"
        right = rp(qty * price)
        d.text((40, y), left, fill=(60, 60, 60), font=f_small)
        d.text((W - 40 - d.textlength(right, font=f), y - 4), right,
               fill=(20, 20, 20), font=f)
        y += 52
    d.line([(40, y), (W - 40, y)], fill=(20, 20, 20), width=3)
    y += 24
    d.text((40, y), "TOTAL", fill=(20, 20, 20), font=f_title)
    t = rp(total)
    d.text((W - 40 - d.textlength(t, font=f_title), y), t,
           fill=(20, 20, 20), font=f_title)
    y += 80
    d.text((40, y), "Tunai        350.000", fill=(60, 60, 60), font=f)
    y += 44
    d.text((40, y), f"Kembali      {rp(350000 - total)}", fill=(60, 60, 60), font=f)
    y += 80
    msg = "Terima kasih!"
    d.text(((W - d.textlength(msg, font=f)) / 2, y), msg, fill=(20, 20, 20), font=f)
    img.save(path)
    return items, total


def handwritten_note(path):
    # Fictional handwritten-style nota: italic serif, uneven lines, "rb" prices.
    lines = [
        ("Nota Warung Bu Sari", True),
        ("2kg beras      30rb", False),
        ("1 minyak       21rb", False),
        ("3 telur        84rb", False),
        ("gula 1kg       17.500", False),
        ("kopi           12rb", False),
        ("-----------------", False),
        ("TOTAL          164.500", True),
    ]
    W, H = 760, 760
    img = Image.new("RGB", (W, H), (250, 246, 232))
    d = ImageDraw.Draw(img)
    random.seed(7)
    y = 60
    for text, bold in lines:
        font = ImageFont.truetype(SERIF_BI if bold else SERIF_I, 44 if bold else 42)
        x = 70 + random.randint(-6, 10)
        d.text((x, y + random.randint(-3, 3)), text, fill=(35, 40, 90), font=font)
        y += 88
    img.save(path)
    return [("Beras 2kg", 1, 30000), ("Minyak", 1, 21000), ("Telur", 3, 28000),
            ("Gula 1kg", 1, 17500), ("Kopi", 1, 12000)], 164500


def hard_receipt(path):
    """Blurry, tilted, low-contrast, one price faded — the hard case."""
    items = [
        ("Susu UHT 1L", 4, 19500),
        ("Roti Tawar", 2, 16000),
        ("Sabun Mandi", 5, 4500),
        ("Shampo Sachet", 12, 1000),
        ("Baterai AA", 2, 13500),
    ]
    total = sum(q * p for _, q, p in items)
    W, H = 760, 900
    img = Image.new("RGB", (W, H), (238, 236, 228))
    d = ImageDraw.Draw(img)
    f_title = ImageFont.truetype(MONO_B, 38)
    f = ImageFont.truetype(MONO, 30)
    f_small = ImageFont.truetype(MONO, 26)
    grey = (105, 105, 105)
    y = 46
    d.text((60, y), "TOKO MAKMUR JAYA", fill=grey, font=f_title); y += 64
    d.text((60, y), "02/01/2027  17:40", fill=grey, font=f_small); y += 56
    for i, (name, qty, price) in enumerate(items):
        # Sabun Mandi price line is badly faded (hard to read on purpose)
        ink = (196, 196, 190) if i == 2 else grey
        d.text((60, y), name, fill=grey, font=f); y += 42
        d.text((60, y), f"  {qty} x {rp(price)}", fill=ink, font=f_small)
        right = rp(qty * price)
        d.text((W - 60 - d.textlength(right, font=f), y - 4), right, fill=ink, font=f)
        y += 54
    y += 8
    d.text((60, y), "TOTAL", fill=grey, font=f_title)
    t = rp(total)
    d.text((W - 60 - d.textlength(t, font=f_title), y), t, fill=grey, font=f_title)
    img = img.rotate(-6, expand=True, fillcolor=(210, 208, 200),
                     resample=Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(1.6))
    img.save(path)
    return items, total


def torn_receipt(path):
    """Printed receipt with one price torn away — must be flagged, not guessed."""
    items = [("Aqua Galon 19L", 1, 21000), ("Gas LPG 3kg", 1, 23000),
             ("Beras 10kg", 1, 135000), ("Minyak 1L", 2, 21000)]
    total = sum(q * p for _, q, p in items)
    W, H = 760, 820
    img = Image.new("RGB", (W, H), (252, 250, 244))
    d = ImageDraw.Draw(img)
    f_title = ImageFont.truetype(MONO_B, 38)
    f = ImageFont.truetype(MONO, 30)
    f_small = ImageFont.truetype(MONO, 26)
    y = 46
    d.text((60, y), "WARUNG SEJAHTERA", fill=(20, 20, 20), font=f_title); y += 70
    for i, (name, qty, price) in enumerate(items):
        d.text((60, y), name, fill=(20, 20, 20), font=f); y += 42
        if i != 2:  # Beras price line is torn off below
            d.text((60, y), f"  {qty} x {rp(price)}", fill=(60, 60, 60), font=f_small)
            right = rp(qty * price)
            d.text((W - 60 - d.textlength(right, font=f), y - 4), right,
                   fill=(20, 20, 20), font=f)
        y += 54
    y += 8
    d.text((60, y), "TOTAL", fill=(20, 20, 20), font=f_title)
    t = rp(total)
    d.text((W - 60 - d.textlength(t, font=f_title), y), t,
           fill=(20, 20, 20), font=f_title)
    # Torn patch over the Beras price area (jagged white polygon + shadow).
    random.seed(3)
    top = 46 + 70 + 2 * 96 + 42
    pts = [(40, top)] + [(x, top + random.randint(-8, 14))
                         for x in range(120, W - 30, 90)] + [(W - 30, top + 52),
                                                            (40, top + 52)]
    d.polygon(pts, fill=(214, 210, 198))
    img.save(path)
    return items, total


if __name__ == "__main__":
    import json, os
    os.makedirs("examples", exist_ok=True)
    truth = {}
    for name, fn in [("struk_bersih.png", printed_receipt),
                     ("nota_tulis_tangan.png", handwritten_note),
                     ("struk_sulit.png", hard_receipt),
                     ("struk_sobek.png", torn_receipt)]:
        items, total = fn(f"examples/{name}")
        truth[name] = {"items": [{"name": n, "qty": q, "unit_price": p}
                                 for n, q, p in items], "total": total}
        print(name, "total", total)
    with open("examples/ground_truth.json", "w") as fh:
        json.dump(truth, fh, indent=2, ensure_ascii=False)
