"""Verify the retained NewMarket share-claims source preflight bytes."""

from __future__ import annotations

import gzip
import hashlib
import html
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ORIGINALS = ROOT / "originals"
CONTRACTS = ORIGINALS / "contracts"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _raw_bytes(path: Path) -> bytes:
    return gzip.decompress(path.read_bytes())


def main() -> None:
    source_manifest = json.loads(
        (CONTRACTS / "manifest.json").read_text(encoding="utf-8")
    )
    checked = 0
    contract_text: dict[str, str] = {}
    for source in source_manifest["sources"]:
        path = CONTRACTS / source["retained_file"]
        compressed = path.read_bytes()
        raw = gzip.decompress(compressed)
        assert _sha256(compressed) == source["compressed_sha256"]
        assert _sha256(raw) == source["raw_sha256"]
        if not source["retained_file"].endswith("-index.htm.gz"):
            visible_text = " ".join(
                html.unescape(
                    re.sub(r"<[^>]+>", " ", raw.decode("utf-8", "replace"))
                ).split()
            )
            contract_text[source["retained_file"]] = re.sub(
                r"\s+([,.;:])", r"\1", visible_text
            )
        checked += 1

    retained_sources = {
        "0001282637-26-000005-index.json.gz": (
            "9d7b1c8b851fdf6e435254c6940a21f906254b4e6eab5ce98b3a990f804374bc"
        ),
        "CIK0001282637.json.gz": (
            "f4c940c83f69d6c2c792defce9e6508da2610f2986098fb7cf462aea776ff6c5"
        ),
        "neu-20251231.htm.gz": (
            "48a4999db331439736f190ffd1512ed3642b18eb858c7f7f266465e625c61343"
        ),
    }
    for name, expected in retained_sources.items():
        assert _sha256(_raw_bytes(ORIGINALS / name)) == expected
        checked += 1

    filing = _raw_bytes(ORIGINALS / "neu-20251231.htm.gz")
    common_share = re.compile(
        rb'<ix:nonFraction[^>]*unitRef="shares"[^>]*contextRef="c-28"'
        rb'[^>]*name="us-gaap:CommonStockSharesOutstanding"[^>]*>9,397,364'
    )
    stock_award = re.compile(
        rb'<ix:nonFraction[^>]*unitRef="shares"[^>]*contextRef="c-159"'
        rb'[^>]*name="us-gaap:ShareBasedCompensationArrangementByShareBasedPaymentAwardEquityInstrumentsOtherThanOptionsNonvestedNumber"'
        rb"[^>]*>38,459"
    )
    assert common_share.search(filing)
    assert stock_award.search(filing)
    assert b"There are no outstanding options, rights, or warrants." in filing

    debt_text = " ".join(
        html.unescape(
            re.sub(r"<[^>]+>", " ", filing.decode("utf-8", "replace"))
        ).split()
    )
    assert "3.78% Senior Notes" in debt_text
    assert "2.70% Senior Notes" in debt_text
    assert "Revolving Credit Facility" in debt_text

    purchase_agreement = contract_text["0001193125-17-003080-d325688dex101.htm.gz"]
    assert "3.78% per annum" in purchase_agreement
    assert "mature January 4, 2029" in purchase_agreement

    base_indenture = contract_text["0001193125-21-085408-d125756dex41.htm.gz"]
    supplemental_indenture = contract_text["0001193125-21-085408-d125756dex42.htm.gz"]
    assert "INDENTURE" in base_indenture
    assert "convertible into or for any other securities" in base_indenture
    assert "2.700% Senior Notes due 2031" in supplemental_indenture
    assert "convertible" not in supplemental_indenture.lower()

    revolving_agreement = contract_text["0001193125-24-014859-d725603dex101.htm.gz"]
    term_loan_agreement = contract_text["0001193125-24-014859-d725603dex102.htm.gz"]
    assert "CREDIT AGREEMENT dated as of January 22, 2024" in revolving_agreement
    assert "TERM LOAN CREDIT AGREEMENT" in term_loan_agreement
    print(
        f"PASS {checked} raw source hashes, share-claims anchors and debt-contract terms"
    )


if __name__ == "__main__":
    main()
