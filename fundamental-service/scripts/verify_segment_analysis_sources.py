"""Check the fixed #502 witnesses against exact retained SEC bytes, offline.

This is an acceptance oracle, not a source admission or publication operation.
It imports no production financial mapping or calculation helper.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from decimal import Decimal, localcontext
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "tests/fixtures/segment-analysis/issue502-source-freeze.json"
IX = {"ix": "http://www.xbrl.org/2013/inlineXBRL"}


def retained(content_root: Path, digest: str) -> bytes:
    raw = (content_root / digest[:2] / (digest + ".bin")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"retained content hash differs: {digest}")
    return raw


def verify(content_root: Path, freeze: Path) -> dict[str, object]:
    expected = json.loads(freeze.read_bytes())
    values: dict[str, Decimal] = {}
    facts: dict[str, dict[str, object]] = {}
    witnesses: dict[str, list[str]] = {
        "numeric": [],
        "narrative": [],
        "absence_review": [],
        "sic": [],
    }
    sources: list[dict[str, object]] = []
    for filing in expected["filings"]:
        accession = filing["accession_number"]
        raw = retained(content_root, filing["primary_sha256"])
        doc = etree.fromstring(raw, etree.XMLParser(recover=True, huge_tree=True))
        contexts = {
            node.get("id"): node for node in doc.xpath('//*[local-name()="context"]')
        }
        units = {
            node.get("id"): node.xpath('.//*[local-name()="measure"]/text()')
            for node in doc.xpath('//*[local-name()="unit"]')
        }
        for fact in filing["facts"]:
            identity = fact["witness_id"]
            nodes = doc.xpath(fact["xpath"], namespaces=IX)
            if len(nodes) != 1:
                raise ValueError(
                    f"required fact locator missing or ambiguous: {identity}"
                )
            node = nodes[0]
            context = contexts[node.get("contextRef")]
            period = context.xpath(
                './/*[local-name()="startDate" or local-name()="endDate" '
                'or local-name()="instant"]/text()'
            )
            dimensions = [
                [member.get("dimension"), member.text]
                for member in context.xpath('.//*[local-name()="explicitMember"]')
            ]
            text = "".join(node.itertext()).strip()
            actual = {
                "concept": node.get("name"),
                "context_id": node.get("contextRef"),
                "period": period,
                "entity": context.xpath('.//*[local-name()="identifier"]/text()'),
                "dimensions": dimensions,
                "raw_text": text,
                "scale": int(node.get("scale", "0")),
                "sign": node.get("sign"),
                "decimals": node.get("decimals"),
                "unit_ref": node.get("unitRef"),
                "unit": units[node.get("unitRef")][0],
                "locator_id": node.get("id"),
            }
            differences = [key for key, value in actual.items() if value != fact[key]]
            if differences:
                raise ValueError(
                    f"required fact identity differs: {identity}: {differences}"
                )
            value = Decimal(text.replace(",", "").replace(" ", ""))
            value *= Decimal(10) ** actual["scale"]
            if actual["sign"] == "-":
                value = -value
            if value != Decimal(fact["value"]):
                raise ValueError(f"original numeric value differs: {identity}")
            if identity in values:
                raise ValueError(f"duplicate required identity: {identity}")
            values[identity] = value
            facts[identity] = fact
            witnesses["numeric"].append(identity)
        for narrative in filing["narrative_witnesses"]:
            identity = narrative["witness_id"]
            nodes = doc.xpath(narrative["xpath"], namespaces=IX)
            if len(nodes) != 1:
                raise ValueError(f"required narrative locator missing: {identity}")
            text = " ".join(" ".join(nodes[0].itertext()).split())
            if (
                narrative["phrase"] not in text
                or hashlib.sha256(text.encode()).hexdigest() != narrative["text_sha256"]
                or not doc.xpath("//*[@id=$identity]", identity=narrative["locator_id"])
            ):
                raise ValueError(f"required narrative evidence differs: {identity}")
            witnesses["narrative"].append(identity)
        normalized = " ".join(" ".join(doc.itertext()).split())
        for term, count in filing["reviewed_kpi_searches"].items():
            pattern = (
                "(?i)(?<![A-Za-z])ARR(?![A-Za-z])"
                if term == "ARR_word"
                else re.escape(term)
            )
            if len(re.findall(pattern, normalized, re.I)) != count or count != 0:
                raise ValueError(
                    f"bounded KPI absence review differs: {accession}:{term}"
                )
            witnesses["absence_review"].append(accession + ":" + term)
        if "-24-" in accession:
            submission = next(
                source
                for source in filing["source_records"]
                if source["uri"].endswith(".txt")
            )
            header = retained(content_root, submission["content_hash"])
            header_text = header[: header.index(b"</SEC-HEADER>")].decode("latin-1")
            match = re.findall(
                r"STANDARD INDUSTRIAL CLASSIFICATION:\s*[^\r\n]+\[([0-9]{4})\]",
                header_text,
            )
            if len(match) != 1:
                raise ValueError(f"SIC witness missing or ambiguous: {accession}")
            witnesses["sic"].append(filing["issuer_id"] + ":" + match[0])
        sources.append(
            {
                "accession_number": accession,
                "primary_sha256": filing["primary_sha256"],
                "available_at": filing["available_at"],
                "numeric_witnesses": len(filing["facts"]),
            }
        )
    for group, identities in expected["expected_witness_sets"].items():
        if sorted(witnesses[group]) != sorted(identities):
            raise ValueError(f"required witness identity set differs: {group}")
    calculations = []
    with localcontext() as context:
        context.prec = 50
        for calculation in expected["expected_calculations"]:
            inputs = [values[identity] for identity in calculation["inputs"]]
            metric = calculation["metric"]
            if metric.endswith("reconciliation"):
                value = sum(inputs[:-1], Decimal(0)) - inputs[-1]
                if metric == "operating_income_reconciliation":
                    for identity in calculation["inputs"][:-1]:
                        if facts[identity]["concept"] != "us-gaap:OperatingIncomeLoss":
                            value -= Decimal(2) * values[identity]
            else:
                value = inputs[0] / inputs[1]
                if metric == "segment_revenue_yoy_growth":
                    value -= Decimal(1)
            if value != Decimal(calculation["value"]):
                raise ValueError(
                    f"independent original arithmetic differs: {calculation}"
                )
            calculations.append({**calculation, "actual_value": format(value, "f")})
    return {
        "protocol": "issue502-independent-source-verification-v1",
        "status": "PASS_SOURCE_ORACLE_ONLY",
        "freeze_sha256": hashlib.sha256(freeze.read_bytes()).hexdigest(),
        "verified_at": datetime.now(UTC).isoformat(),
        "sources": sources,
        "witnesses": witnesses,
        "calculations": calculations,
        "not_evaluated": [
            "new mapping/publication",
            "source admission",
            "API/workspace",
            "release delivery",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content-root", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, default=FREEZE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    code = 0
    try:
        result = verify(args.content_root, args.freeze)
    except (OSError, ValueError, KeyError, IndexError, etree.XMLSyntaxError) as error:
        code = 2
        result = {"status": "FAIL", "error": str(error)}
    if args.output.exists():
        raise SystemExit("output exists; preserve the earlier run and use a new path")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["status"])
    raise SystemExit(code)


if __name__ == "__main__":
    main()
