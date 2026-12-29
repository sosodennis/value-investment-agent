from __future__ import annotations
import gzip
import hashlib
import json
from pathlib import Path
from lxml import html

ROOT = Path(__file__).resolve().parent
manifest = json.loads((ROOT / "originals/manifest.json").read_text())
expected = {
    "fy2024": "13eceda51d13d7ff96c105a518d88e862086c8a3c298fe05cdaedda97abf54ac",
    "fy2025": "5b2c1a0867bc5b49201536cfb67fb02b37468a34258b2c9b2abc27991cdaea5c",
    "fy2026": "40c0836d77f763461409f8297bc1a8a6e5d2007aa819c995ef1535a6a70fe0cc",
    "q3-2026": "1c2b3834e41c9985459a58585a5edfff0e4b7e9b262174cf0d801d587b466234",
}
texts = {}
for item in manifest["sources"]:
    assert item["raw_sha256"] == expected[item["name"]]
    blob = (ROOT / item["retained_file"]).read_bytes()
    assert hashlib.sha256(blob).hexdigest() == item["compressed_sha256"]
    raw = gzip.decompress(blob)
    assert (
        len(raw) == item["raw_bytes"]
        and hashlib.sha256(raw).hexdigest() == item["raw_sha256"]
    )
    texts[item["name"]] = " ".join(html.fromstring(raw).text_content().split())
checks = (
    (
        "q3-2026",
        "issued and outstanding – 10,994,430 shares at September 30, " "2026",
    ),
    ("q3-2026", "Outstanding at September 30, 2026 1,709,909"),
    ("q3-2026", "all 159,722 warrants remain outstanding and unexercised"),
    (
        "q3-2026",
        "warrants to purchase 159,722 shares of common stock at an exercise price of $4.21 per share",
    ),
    ("q3-2026", "Depreciation and amortization 65,271"),
)
for name, phrase in checks:
    assert phrase.casefold() in texts[name].casefold(), (name, phrase)
for name in ("fy2024", "fy2025", "fy2026"):
    assert "cash flows from operating activities" in texts[name].casefold(), name
print("PASS_SOURCE_PREFLIGHT_CONDITIONAL_NO_GO")
print("measurement_date=2026-09-30")
print("first_unproved_role=convertible_instruments")
print("known_present_roles=equity_awards,warrants")
