"""Inventory original Inline XBRL facts, units, and contexts for issue #507."""

from __future__ import annotations

import json
from typing import Any

from lxml import etree

from reproduce_source_coverage import OriginalInventory

INLINE_NAMESPACES = {
    "http://www.xbrl.org/2013/inlineXBRL",
    "http://www.xbrl.org/2008/inlineXBRL",
}
XBRLI_NAMESPACE = "http://www.xbrl.org/2003/instance"
XBRLDI_NAMESPACE = "http://xbrl.org/2006/xbrldi"


def source_fact_inventory(
    raw: bytes, original: OriginalInventory
) -> tuple[etree._Element, list[dict[str, Any]]]:
    parser = etree.XMLParser(
        recover=True, resolve_entities=False, load_dtd=False, no_network=True
    )
    document = etree.fromstring(raw, parser)
    contexts = {
        context.get("id"): context
        for context in document.iter()
        if context.tag == f"{{{XBRLI_NAMESPACE}}}context"
    }
    units = {
        unit.get("id"): unit
        for unit in document.iter()
        if unit.tag == f"{{{XBRLI_NAMESPACE}}}unit"
    }
    facts: list[dict[str, Any]] = []
    for element in document.iter():
        if (
            not isinstance(element.tag, str)
            or etree.QName(element).namespace not in INLINE_NAMESPACES
            or not element.get("name")
        ):
            continue
        qname = element.get("name") or ""
        prefix, _, local_name = qname.partition(":")
        context_ref = element.get("contextRef")
        unit_ref = element.get("unitRef")
        facts.append(
            {
                "element_type": etree.QName(element).localname,
                "qname": qname,
                "name_prefix": prefix or None,
                "namespace_uri": element.nsmap.get(prefix or None),
                "namespace_binding_resolved": (prefix or None) in element.nsmap,
                "local_name": local_name,
                "context_id": context_ref,
                "source_context_present": context_ref in contexts
                if context_ref
                else False,
                "element_id": element.get("id"),
                "unit_ref": unit_ref,
                "source_unit_present": unit_ref in units
                if unit_ref is not None
                else etree.QName(element).localname != "nonFraction",
                "scale": element.get("scale"),
                "sign": element.get("sign"),
                "decimals": element.get("decimals"),
                "format": element.get("format"),
                "escape": element.get("escape") == "true",
                "continued_at": element.get("continuedAt"),
                "has_child_elements": any(
                    isinstance(child.tag, str) for child in element
                ),
                "raw_value": " ".join("".join(element.itertext()).split()),
            }
        )
    return document, facts


def context_record(context: etree._Element | None) -> dict[str, Any] | None:
    if context is None:
        return None
    identifier = context.find(f".//{{{XBRLI_NAMESPACE}}}identifier")
    period = context.find(f"{{{XBRLI_NAMESPACE}}}period")
    if period is None:
        return None
    instant = period.find(f"{{{XBRLI_NAMESPACE}}}instant")
    start = period.find(f"{{{XBRLI_NAMESPACE}}}startDate")
    end = period.find(f"{{{XBRLI_NAMESPACE}}}endDate")
    dimensions = []
    for member in context.iter():
        if member.tag == f"{{{XBRLDI_NAMESPACE}}}explicitMember":
            dimensions.append(
                {
                    "kind": "explicit",
                    "dimension": member.get("dimension"),
                    "member": (member.text or "").strip(),
                }
            )
        elif member.tag == f"{{{XBRLDI_NAMESPACE}}}typedMember":
            children = [child for child in member if isinstance(child.tag, str)]
            if len(children) != 1:
                raise ValueError("source typed dimension requires one XML member")
            child = children[0]
            identity = {
                "format": "xbrl-typed-dimension-xml-v1",
                "namespaces": [
                    [prefix or "", uri]
                    for prefix, uri in sorted(
                        child.nsmap.items(), key=lambda item: item[0] or ""
                    )
                    if uri is not None
                ],
                "xml": etree.tostring(
                    child, method="c14n", exclusive=False, with_comments=False
                ).decode("utf-8"),
            }
            dimensions.append(
                {
                    "kind": "typed",
                    "dimension": member.get("dimension"),
                    "member": "typed:"
                    + json.dumps(
                        identity,
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":"),
                    ),
                }
            )
    return {
        "entity_scheme": identifier.get("scheme") if identifier is not None else None,
        "entity_identifier": "".join(identifier.itertext()).strip()
        if identifier is not None
        else None,
        "instant": (instant.text or "").strip() if instant is not None else None,
        "period_start": (start.text or "").strip() if start is not None else None,
        "period_end": (end.text or "").strip() if end is not None else None,
        "dimensions": sorted(
            dimensions,
            key=lambda item: (item["dimension"] or "", item["member"]),
        ),
    }


def context_info(
    document: etree._Element, context_id: str | None
) -> dict[str, Any] | None:
    context = next(
        (
            item
            for item in document.iter()
            if item.tag == f"{{{XBRLI_NAMESPACE}}}context"
            and item.get("id") == context_id
        ),
        None,
    )
    return context_record(context)
