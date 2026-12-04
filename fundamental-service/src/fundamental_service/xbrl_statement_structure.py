"""Source observations from Arelle's effective networks and inline fact locations."""

from __future__ import annotations

import hashlib
from decimal import Decimal
from pathlib import Path
from typing import Literal

from arelle import XbrlConst
from arelle.ModelDtsObject import ModelConcept
from arelle.ModelXbrl import ModelXbrl
from pydantic import BaseModel, ConfigDict, Field

from .serialization import sha256_digest


class StructureModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class XbrlStatementRelationshipV1(StructureModel):
    arcrole: str
    role_uri: str
    from_concept: str
    from_namespace: str
    to_concept: str
    to_namespace: str
    order: Decimal
    weight: Decimal | None
    preferred_label: str | None
    target_role: str | None
    document_name: str
    document_hash: str = Field(pattern=r"^[0-9a-f]{64}$")


class XbrlStatementRoleV1(StructureModel):
    role_uri: str
    definitions: tuple[str, ...]


class XbrlStatementConceptV1(StructureModel):
    concept: str
    namespace: str
    local_name: str
    period_type: str | None
    balance: str | None
    is_abstract: bool
    is_monetary: bool
    type_qname: str | None


class XbrlFactOccurrenceV1(StructureModel):
    fact_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    concept: str
    context_id: str
    document_name: str
    document_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    element_path: str
    element_id: str | None
    table_path: str | None
    row_path: str | None
    table_index: int | None
    row_index: int | None
    row_text: str
    hidden: bool


class XbrlStatementStructureV1(StructureModel):
    protocol: Literal["arelle-statement-structure-v1"] = "arelle-statement-structure-v1"
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    relationships: tuple[XbrlStatementRelationshipV1, ...]
    roles: tuple[XbrlStatementRoleV1, ...]
    concepts: tuple[XbrlStatementConceptV1, ...]
    occurrences: tuple[XbrlFactOccurrenceV1, ...]

    @property
    def digest(self) -> str:
        return sha256_digest(self)


def extract_statement_structure(
    model: ModelXbrl,
    *,
    parser_input_hash: str,
    fact_digests: dict[int, str],
) -> XbrlStatementStructureV1:
    """Retain observations only. The mapping owner decides their accounting meaning."""
    hashes: dict[str, str] = {}

    def document_hash(filename: str) -> str:
        if filename not in hashes:
            hashes[filename] = hashlib.sha256(Path(filename).read_bytes()).hexdigest()
        return hashes[filename]

    relationships: list[XbrlStatementRelationshipV1] = []
    concepts: dict[tuple[str, str], XbrlStatementConceptV1] = {}
    role_uris: set[str] = set()

    def concept_observation(concept: ModelConcept) -> None:
        key = str(concept.qname), str(concept.qname.namespaceURI)
        concepts[key] = XbrlStatementConceptV1(
            concept=key[0],
            namespace=key[1],
            local_name=concept.qname.localName,
            period_type=concept.periodType,
            balance=concept.balance,
            is_abstract=concept.isAbstract,
            is_monetary=concept.isMonetary,
            type_qname=str(concept.typeQname)
            if concept.typeQname is not None
            else None,
        )

    for arcrole in (
        XbrlConst.parentChild,
        XbrlConst.summationItem,
        XbrlConst.all,
        XbrlConst.notAll,
        XbrlConst.dimensionDomain,
        XbrlConst.domainMember,
    ):
        for relation in model.relationshipSet(arcrole).modelRelationships:
            parent, child = relation.fromModelObject, relation.toModelObject
            if not isinstance(parent, ModelConcept) or not isinstance(
                child, ModelConcept
            ):
                continue
            if len(relationships) >= 50_000:
                raise ValueError("statement structure exceeds relationship limit")
            concept_observation(parent)
            concept_observation(child)
            role_uris.add(relation.linkrole)
            filename = relation.modelDocument.filepath
            relationships.append(
                XbrlStatementRelationshipV1(
                    arcrole=arcrole,
                    role_uri=relation.linkrole,
                    from_concept=str(parent.qname),
                    from_namespace=str(parent.qname.namespaceURI),
                    to_concept=str(child.qname),
                    to_namespace=str(child.qname.namespaceURI),
                    order=Decimal(str(relation.order)),
                    weight=Decimal(str(relation.weight))
                    if relation.weight is not None
                    else None,
                    preferred_label=relation.preferredLabel,
                    target_role=relation.targetRole,
                    document_name=Path(filename).name,
                    document_hash=document_hash(filename),
                )
            )
    occurrences: list[XbrlFactOccurrenceV1] = []
    table_positions: dict[str, dict[object, int]] = {}
    row_positions: dict[tuple[str, str], dict[object, int]] = {}
    for fact in model.facts:
        digest = fact_digests.get(fact.objectIndex)
        if digest is None:
            continue
        if len(occurrences) >= 50_000:
            raise ValueError("statement structure exceeds occurrence limit")
        if fact.concept is not None:
            concept_observation(fact.concept)
        filename = fact.modelDocument.filepath
        ancestors = tuple(fact.iterancestors())
        table = next((e for e in ancestors if e.localName == "table"), None)
        row = next((e for e in ancestors if e.localName == "tr"), None)
        tree = fact.getroottree()
        table_path = tree.getpath(table) if table is not None else None
        if table is not None and filename not in table_positions:
            table_positions[filename] = {
                element: index
                for index, element in enumerate(
                    e
                    for e in tree.getroot().iter()
                    if getattr(e, "localName", None) == "table"
                )
            }
        table_key = (filename, table_path or "")
        if table is not None and table_key not in row_positions:
            row_positions[table_key] = {
                element: index
                for index, element in enumerate(
                    e for e in table.iter() if getattr(e, "localName", None) == "tr"
                )
            }
        hidden = any(
            e.localName == "hidden"
            or e.get("hidden") is not None
            or "display:none" in "".join(e.get("style", "").lower().split())
            or "visibility:hidden" in "".join(e.get("style", "").lower().split())
            for e in (fact, *ancestors)
        )
        occurrences.append(
            XbrlFactOccurrenceV1(
                fact_digest=digest,
                concept=str(fact.qname),
                context_id=fact.contextID,
                document_name=Path(filename).name,
                document_hash=document_hash(filename),
                element_path=tree.getpath(fact),
                element_id=fact.get("id"),
                table_path=table_path,
                row_path=tree.getpath(row) if row is not None else None,
                table_index=table_positions.get(filename, {}).get(table),
                row_index=row_positions.get(table_key, {}).get(row),
                row_text=" ".join(" ".join(row.itertext()).split())[:1024]
                if row is not None
                else "",
                hidden=hidden,
            )
        )
    return XbrlStatementStructureV1(
        parser_input_hash=parser_input_hash,
        relationships=tuple(sorted(relationships, key=sha256_digest)),
        roles=tuple(
            XbrlStatementRoleV1(
                role_uri=uri,
                definitions=tuple(
                    sorted(
                        {
                            role.definition
                            for role in model.roleTypes.get(uri, ())
                            if role.definition
                        }
                    )
                ),
            )
            for uri in sorted(role_uris)
        ),
        concepts=tuple(concepts[key] for key in sorted(concepts)),
        occurrences=tuple(sorted(occurrences, key=sha256_digest)),
    )
