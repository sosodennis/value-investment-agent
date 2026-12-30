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
expected_debt_contracts = {
    "precision_ex1004.htm.gz": "c160bc09599c44e6bbae191ddb6e01ead8975edba2588bebd425061b969ea12f",
    "precision_ex1005.htm.gz": "590a587c57d8c994d87982503f3d1fc5c14e943f84052ff826233c4fb7d116c1",
    "precision_ex1006.htm.gz": "8764ffbf2d731ec5b100e32431be712b48e922605f830b937fd78d4b1ed4babc",
    "poci_ex1001.htm.gz": "8fa5a7d46f6a096202ed92352f2315788ddc51432d7c9899afaadfe87784c583",
    "poci_ex1002.htm.gz": "6eef1e87649b6f2205ac04f8fd7bd74a238b61b98fac287a3a3ce1eda0820809",
    "poci_ex1003.htm.gz": "aa8283e10087f7b12f4794629a0d43ba7aa1e3f7cde8081eba1c3c05f7e152f5",
    "poci_ex1030.htm.gz": "9def0135efb16faec143f0f153444197f9a33300b7bc905249106e9a72c3b261",
    "poci_ex1031.htm.gz": "78452b1b357c2e139cd06a2badeee9fa955a9e1dd9b766540d76283ffa3489ce",
    "poci_ex1033.htm.gz": "a253fe049d7807687fa53fe23ff2f55aeb970252d79d1b2b70e1c788021565f9",
    "poci_ex1034.htm.gz": "32603eff41058dbdff3ae50470b661901ef2da6c6d674156c75ede18738fb2bc",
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
debt_contracts = ROOT / "originals/debt-contracts"
debt_manifest = json.loads((debt_contracts / "manifest.json").read_text())
debt_sources = {
    Path(item["retained_file"]).name: item for item in debt_manifest["sources"]
}
assert set(debt_sources) == set(expected_debt_contracts)
for filename, digest in expected_debt_contracts.items():
    compressed = (debt_contracts / filename).read_bytes()
    assert (
        hashlib.sha256(compressed).hexdigest()
        == debt_sources[filename]["compressed_sha256"]
    )
    raw = gzip.decompress(compressed)
    assert hashlib.sha256(raw).hexdigest() == digest
    contract_text = " ".join(html.fromstring(raw).text_content().split()).casefold()
    assert "convertible" not in contract_text, filename
    assert "exchangeable" not in contract_text, filename
print("PASS_SOURCE_PREFLIGHT_CONDITIONAL_NO_GO")
print("measurement_date=2026-09-30")
print("first_unproved_role=convertible_instruments")
print("known_present_roles=equity_awards,warrants")
