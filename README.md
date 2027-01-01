# StoreReceipt 🧾

**Photo of an Indonesian warung receipt in → tidy table + WhatsApp reorder
list out.** Built for the VisionPsy Hackathon (Tether QVAC, DoraHacks),
Track 01 — Everyday apps.

Millions of Indonesian micro-shops (*warung*) still write receipts by hand
or print simple thermal notes: prices like `72.000`, shorthand like `30rb`,
no app, no cloud. StoreReceipt reads that photo **fully on-device** with
**QVAC VisionPsy2-850M**, then re-checks every number in deterministic
code. Readings the model is unsure about are flagged **"cek lagi"**
(please check) instead of being guessed — a wrong total is worse than an
honest flag.

## What it does

1. **VisionPsy2 reads** the receipt (printed or handwritten nota) and
   returns structured JSON: shop, items, qty, unit price, line total,
   printed total, and an `uncertain` flag per item.
2. **Code validates**: Indonesian price formats are parsed
   (`72.000` → 72000, `30rb` → 30000, `1,5jt` → 1500000), missing line
   totals are derived, `qty × unit_price` is checked against each line,
   and the item sum is checked against the printed TOTAL.
3. **You get** a clean table, a ✅/⚠️ verdict on whether the receipt adds
   up, explicit warnings for every shaky reading, and a WhatsApp-ready
   reorder list (`*DAFTAR BELANJA ULANG*`) to send back to the shop.

## Run it

Requirements: Python 3.10+ (stdlib only), ~600 MB disk, CPU only.
Tested on a 4-core Linux VM, 7.8 GiB RAM; one receipt takes ~50 s.

```bash
# 1. Download the official VisionPsy2-850M GGUF pair (~578 MB)
pip install -U huggingface_hub
hf download qvac/VisionPsy2-850M-GGUF \
  VisionPsy2-850M-q4_k_m-imat.gguf mmproj-VisionPsy2-850M-q8.gguf \
  --local-dir models

# 2. Get a recent llama.cpp build (needs Qwen3.5 support), e.g. b13880
#    https://github.com/ggml-org/llama.cpp/releases
./llama.cpp-bin/llama-server \
  -m models/VisionPsy2-850M-q4_k_m-imat.gguf \
  --mmproj models/mmproj-VisionPsy2-850M-q8.gguf \
  -c 4096 -ngl 0 -t 4 --jinja --parallel 1 --port 8899

# 3. Read a receipt (CLI) …
python3 store_receipt.py examples/struk_bersih.png
python3 store_receipt.py examples/struk_sulit.png --json

#    … or use the tiny web UI
python3 webapp.py 8765   # http://127.0.0.1:8765
```

Model: **QVAC VisionPsy2-850M**, `q4_k_m-imat` LM + Q8 mmproj, temperature
0, `--jinja` chat template. The exact prompt is in `store_receipt.py`
(`PROMPT`). Set `STORE_RECEIPT_LLAMA_URL` if your llama-server runs elsewhere.

## Examples & tests

`examples/` holds four **synthetic, fictional** receipts (regenerate with
`python3 make_examples.py`; ground truth in `examples/ground_truth.json`):

| Case | What it tests |
|---|---|
| `struk_bersih.png` | clean printed receipt, 6 items |
| `nota_tulis_tangan.png` | handwritten-style nota, `rb` shorthand |
| `struk_sulit.png` | hard case: tilted, blurred, low contrast, one price faded out |
| `struk_sobek.png` | torn receipt: one price physically missing — flagged, not guessed |

Raw model replies + validated results: `results/*.json`. Summary and
hard-case analysis: [RESULTS.md](RESULTS.md).

```bash
python3 -m unittest test_receipt_core -v   # deterministic layer, no model
```

## Design notes

- **The model reads, code counts.** VisionPsy2 is asked for JSON only;
  all arithmetic is redone in `receipt_core.py`. If the receipt doesn't
  add up, StoreReceipt says so instead of silently "fixing" it.
- **Uncertainty is a feature.** The prompt forbids guessing unreadable
  prices (`null` + `uncertain: true`), and validation flags them in the
  table `(?)`, the warnings, and the WhatsApp list `(cek lagi)`.
- **Private by default.** Inference is local (llama.cpp); receipt photos
  never leave the device. No accounts, no API keys.

## Layout

```
store_receipt.py    CLI + VisionPsy2 client + prompt
receipt_core.py   price parsing, normalization, validation, formatting
webapp.py         stdlib web UI (upload → table + WA list)
make_examples.py  synthetic receipt generator (fictional data)
examples/         4 sample receipts + ground truth
results/          raw + validated outputs per example
RESULTS.md        expected vs model vs final, hard-case notes
test_receipt_core.py
```

## License

MIT. Model weights: QVAC VisionPsy2 by Tether AI Research (Apache 2.0),
downloaded separately — not included in this repo.
