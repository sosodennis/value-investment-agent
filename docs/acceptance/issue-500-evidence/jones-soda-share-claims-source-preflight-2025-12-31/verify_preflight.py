"""Verify retained Jones Soda share-claims source anchors."""

from __future__ import annotations

import gzip
import hashlib
import html
import json
import re
from pathlib import Path

from lxml import etree


ROOT = Path(__file__).resolve().parent
ORIGINALS = ROOT / "originals"


def main() -> None:
    manifest = json.loads((ORIGINALS / "manifest.json").read_text())
    checked = 0
    raw_by_key: dict[str, bytes] = {}
    for source in manifest["sources"]:
        compressed = (ORIGINALS / source["retained_file"]).read_bytes()
        raw = gzip.decompress(compressed)
        assert hashlib.sha256(compressed).hexdigest() == source["compressed_sha256"]
        assert hashlib.sha256(raw).hexdigest() == source["raw_sha256"]
        raw_by_key[source["key"]] = raw
        checked += 1

    filing_text = " ".join(
        html.unescape(
            etree.tostring(
                etree.HTML(raw_by_key["source"]), method="text", encoding="unicode"
            )
        ).split()
    )
    assert "Issued and outstanding shares" in filing_text
    assert "118,227,478 shares" in filing_text
    assert "outstanding stock options amounting to 15,373,243" in filing_text
    assert "outstanding warrants of 6,945,400" in filing_text
    assert "outstanding restricted share units of 553,439" in filing_text
    assert not re.search(
        r"no\s+(?:outstanding\s+)?convertible\s+(?:instruments?|securities?)",
        filing_text,
        re.IGNORECASE,
    )
    print(
        f"PASS {checked} raw source hashes and Jones Soda common/award/warrant anchors"
    )


if __name__ == "__main__":
    main()
