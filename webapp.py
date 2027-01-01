#!/usr/bin/env python3
"""Tiny stdlib web UI for StoreReceipt: upload a receipt photo, get the table
+ WhatsApp reorder list. No dependencies. Run: python3 webapp.py [port]"""
import cgi
import html
import os
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer

from store_receipt import read_receipt, render

PAGE = """<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>StoreReceipt</title>
<style>body{{font-family:system-ui,sans-serif;max-width:640px;margin:2rem auto;
padding:0 1rem;background:#fff8ec;color:#222}}pre{{background:#fff;border:1px
solid #e5d9bd;border-radius:12px;padding:1rem;white-space:pre-wrap}}
button{{background:#1a7f37;color:#fff;border:0;border-radius:10px;
padding:.7rem 1.2rem;font-size:1rem}}</style></head><body>
<h1>🧾 StoreReceipt</h1>
<p>Foto nota/struk warung → tabel rapi + daftar belanja ulang siap WhatsApp.
Dibaca lokal oleh QVAC VisionPsy2, hitungan dicek kode, bacaan ragu
ditandai <b>cek lagi</b>.</p>
<form method="post" enctype="multipart/form-data">
<input type="file" name="receipt" accept="image/*" required>
<button type="submit">Baca struk</button></form>
{result}</body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, body):
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send(PAGE.format(result=""))

    def do_POST(self):
        form = cgi.FieldStorage(fp=self.rfile, headers=self.headers,
                                environ={"REQUEST_METHOD": "POST"})
        item = form["receipt"]
        suffix = os.path.splitext(item.filename or "struk.png")[1] or ".png"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as fh:
            fh.write(item.file.read())
            path = fh.name
        try:
            result = read_receipt(path)
            text = render(result)
            block = (f"<h2>Hasil ({result['elapsed_s']} detik)</h2>"
                     f"<pre>{html.escape(text)}</pre>")
        except Exception as exc:  # keep the demo honest, show the failure
            block = f"<pre>Gagal membaca: {html.escape(str(exc))}</pre>"
        finally:
            os.unlink(path)
        self._send(PAGE.format(result=block))

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"StoreReceipt web UI: http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
