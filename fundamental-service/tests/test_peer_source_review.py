"""Independent checks of exact original primary rows, outside the production mapper."""

import hashlib
import json
import os
from decimal import Decimal
from pathlib import Path

from lxml import html
import pytest

REVIEW = json.loads(
    (
        Path(__file__).parent
        / "fixtures/peer-comparison/issue504-primary-source-review.json"
    ).read_text()
)


@pytest.mark.parametrize(
    "filing", REVIEW["filings"], ids=lambda f: f["accession_number"]
)
def test_reviewed_primary_row_contexts_values_and_hash_match_retained_original(filing):
    configured = os.getenv("PEER_RETAINED_ORIGINALS_ROOT")
    if not configured:
        pytest.skip(
            "requires retained issue504 originals; admission is verified separately"
        )
    path = Path(configured) / filing["accession_number"] / "primary.html"
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == filing["source_sha256"]
    tree = html.fromstring(raw)
    tables = list(tree.iter("table"))

    def local_name(node):
        return node.tag.split(":")[-1] if isinstance(node.tag, str) else ""

    contexts = {n.get("id"): n for n in tree.iter() if local_name(n) == "context"}
    for reviewed in filing["rows"].values():
        row = list(tables[reviewed["table_index"]].iter("tr"))[reviewed["row_index"]]
        facts = [
            f
            for f in row.iter()
            if local_name(f) == "nonfraction" and f.get("name") == reviewed["concept"]
        ]
        assert {f.get("contextref") for f in facts} == set(reviewed["contexts"])
        for witness in reviewed["witnesses"]:
            matches = [
                f
                for f in facts
                if f.get("id") == witness["fact_id"]
                and f.get("contextref") == witness["context_id"]
            ]
            assert len(matches) == 1
            fact = matches[0]
            ctx = contexts[witness["context_id"]]
            assert not any(
                local_name(n) in {"explicitmember", "typedmember"} for n in ctx.iter()
            )
            assert [
                n.text
                for n in ctx.iter()
                if local_name(n) in {"instant", "startdate", "enddate"}
            ] == witness["dates"]
            amount = (
                Decimal(0)
                if fact.get("format") == "ixt:fixed-zero"
                else Decimal("".join(fact.itertext()).replace(",", "").strip())
            )
            amount *= Decimal(10) ** int(fact.get("scale", "0"))
            if fact.get("sign") == "-":
                amount = -amount
            assert amount == Decimal(witness["value"])
