"""Read the exact US-GAAP namespace from a retained SEC source package."""

from __future__ import annotations

import re
from collections.abc import Mapping
from io import BytesIO

from lxml import etree

from .source_errors import SnapshotError

_US_GAAP = re.compile(r"http://(?:fasb\.org|xbrl\.us)/us-gaap/20[0-9]{2}(?:-01-31)?")


def package_us_gaap_namespace(
    members: Mapping[str, bytes],
    *,
    schema_filename: str,
    documents: tuple[str, ...],
) -> str:
    """Select a validation resource hint, without granting financial admission."""
    namespaces: set[str] = set()
    imports: set[str] = set()
    for filename in dict.fromkeys((schema_filename, *documents)):
        try:
            document = etree.parse(
                BytesIO(members[filename]),
                etree.XMLParser(
                    resolve_entities=False, no_network=True, huge_tree=True
                ),
            )
            if document.docinfo.doctype:
                raise ValueError("source package must not declare a DTD")
        except (KeyError, ValueError, etree.XMLSyntaxError) as error:
            raise SnapshotError(
                "SOURCE_TAXONOMY_NAMESPACE_INVALID",
                "retained schema or original XBRL cannot establish a namespace",
            ) from error
        for element in document.iter():
            namespaces.update(
                uri for uri in element.nsmap.values() if _US_GAAP.fullmatch(uri)
            )
            if element.tag == "{http://www.w3.org/2001/XMLSchema}import":
                namespace = element.get("namespace", "")
                if _US_GAAP.fullmatch(namespace):
                    namespaces.add(namespace)
                    if filename == schema_filename:
                        imports.add(namespace)
    if len(imports) != 1 or namespaces != imports:
        raise SnapshotError(
            "SOURCE_TAXONOMY_NAMESPACE_INVALID",
            "retained source package has no unique US-GAAP namespace",
        )
    return next(iter(namespaces))
