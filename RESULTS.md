# RESULTS — StoreReceipt on QVAC VisionPsy2-850M

Setup: VisionPsy2-850M `q4_k_m-imat` GGUF + Q8 mmproj (official
`qvac/VisionPsy2-850M-GGUF`), llama.cpp b13880 `llama-server`, CPU-only
(4 threads, `-c 4096 --jinja --parallel 1`), temperature 0, prompt in
`store_receipt.py`. Device: 4-core Linux VM, 7.8 GiB RAM. All receipts are
synthetic/fictional (`make_examples.py`, ground truth in
`examples/ground_truth.json`). Raw model replies: `results/*.json`.

| Case | Expected total | Model reading | Final (after code validation) | Time |
|---|---|---|---|---|
| `struk_bersih.png` printed, 6 items | 323.500 | all 6 items exact | ✅ table + WA list, total matches | ~34–56 s |
| `nota_tulis_tangan.png` handwritten, `rb` shorthand | 164.500 | items exact, but "3 telur 84rb" read as unit price ×3 = 252.000 | ✅ corrected + flagged (see below), total matches | ~29–41 s |
| `struk_sulit.png` tilted/blurred/faded price | 171.500 | all 5 items exact, incl. faded Sabun Mandi 4.500 | ✅ total matches | ~56 s |
| `struk_sobek.png` one price torn away | 221.000 | Beras 10kg price `null`, `uncertain: true` | ⚠️ flagged "cek lagi", mismatch reported, **not guessed** | ~25–40 s |

## Hard cases: expectation vs model vs final

### 1. Handwritten nota — single-price line (confusing case)
- **Expected:** `3 telur 84rb` = 3 eggs, line total Rp84.000
  (unit Rp28.000); receipt total Rp164.500.
- **Model answered:** qty 3, unit_price `"84rb"`, line_total `"252rb"` —
  it multiplied a line total as if it were a unit price. Everything else
  (incl. `30rb`, `17.500`) was exact.
- **Final:** deterministic reconciliation in `receipt_core.py`
  (`repair_single_price`): treating 84.000 as the line total is the only
  reading that makes the items sum to the printed total, so it is applied,
  the item is marked uncertain `(?)` / `(cek lagi)`, and a warning explains
  the correction. Final total 164.500 ✅.
- **Improvement idea:** fine-tune or few-shot the nota convention
  ("one price on a line = line total"); the prompt already states it, the
  850M model still overrides it — code reconciliation is the safety net.

### 2. Torn receipt — missing price (incomplete case)
- **Expected:** Beras 10kg price physically absent; honest answer is
  "unknown", total cannot be verified from items alone.
- **Model answered:** `unit_price: null`, `uncertain: true` (line_total
  `"0"`, normalized to unknown in code). No hallucinated price.
- **Final:** row shown as `Beras 10kg (?)  1 x ?  ?`, warnings
  "harga tidak terbaca — cek lagi" + sum/total mismatch (86.000 vs
  221.000). The user is told exactly what to check.
- **Improvement idea:** suggest the missing amount (221.000 − 86.000 =
  135.000) as a clearly-labelled *inference from the printed total*, never
  as a reading.

### 3. Blurred/tilted/faded (blur case)
- **Expected:** 5 items, total 171.500; Sabun Mandi price line faded to
  near-invisible.
- **Model answered:** everything exact, including the faded 4.500/22.500.
  No correction needed; validation confirmed qty × unit = line for all
  rows and sum = printed total.

### Failure found & fixed during development
First prompt version let the model emit prices as JSON **numbers**:
Indonesian `72.000` collapsed to `72.0`, `164.500` to `164.5`. Fixed by
(1) requiring prices copied exactly as JSON **strings**, and
(2) code safeguards (`parse_price` thousand-collapse handling +
`rescale_if_needed` ×1000 reconciliation, always with a warning).
Unit tests cover both (`test_receipt_core.py`, 9 tests).

## Honest limits
- Synthetic receipts are cleaner than real phone photos; real-world
  accuracy (glare, crumpled thermal paper, true handwriting) will be lower.
  The uncertainty flags + arithmetic checks are designed for exactly that.
- ~25–56 s per receipt on this small CPU VM; fine for a warung owner
  digitizing a day's nota, not for real-time checkout.
- Item names keep the receipt's wording ("2kg beras"); no product
  normalization yet.
