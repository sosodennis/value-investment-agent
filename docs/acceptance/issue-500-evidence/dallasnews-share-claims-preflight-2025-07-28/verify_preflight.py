from __future__ import annotations
import gzip
import hashlib
import json
from pathlib import Path
from lxml import html

ROOT = Path(__file__).resolve().parent
manifest = json.loads((ROOT / "originals/manifest.json").read_text())
expected = {
    "q2-10q": "d9e7d167ee7807827337da2b733cc9d63552213da32414fbe0ccda2138f233df",
    "merger-amendment": "b11269da6a99699f90206126a7cb1bd23015cafb63468afc0c31b3752f4fff0d",
    "rights-agreement": "bf74b7e1640c9fcd24807239b62a2b3ec8421c60c65e24b3a9832314d4ae9214",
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
        "q2-10q",
        "Shares of Common Stock outstanding at July 28, 2025: " "5,352,490 shares",
    ),
    (
        "q2-10q",
        "4,739,025 shares of Series A Common Stock and 613,465 shares of Series B Common Stock",
    ),
    (
        "q2-10q",
        "There were no options or RSUs outstanding as of June 30, 2025 and 2024",
    ),
    (
        "merger-amendment",
        "no outstanding securities of the Company convertible into or exchangeable for shares of capital stock",
    ),
    (
        "merger-amendment",
        "no outstanding shares of restricted stock, restricted stock units, stock appreciation rights",
    ),
    ("merger-amendment", "except the Rights Agreement"),
    ("rights-agreement", "one Right per share of Common Stock"),
)
for name, phrase in checks:
    assert phrase.casefold() in texts[name].casefold(), (name, phrase)
print("PASS_SOURCE_PREFLIGHT_CONDITIONAL_NO_GO")
print("proposed_measurement_date=2025-07-28")
print("first_unproved_role=exact_date_all_holder_claims")
print("known_exception=Rights Agreement")
