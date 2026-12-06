"""Source observations from Arelle's effective networks and inline fact locations."""

from __future__ import annotations

import hashlib
import re
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

from arelle import XbrlConst
from arelle.ModelDtsObject import ModelConcept
from arelle.ModelObject import ModelObject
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


class XbrlStatementCellV1(StructureModel):
    cell_path: str
    column_index: int
    colspan: int
    rowspan: int
    text: str
    unmapped_text: tuple[tuple[str, str], ...]
    fact_digests: tuple[str, ...]
    nil_fact_digests: tuple[str, ...]
    hidden: bool
    nested_table: bool


class XbrlStatementRowV1(StructureModel):
    document_name: str
    document_hash: str
    table_path: str
    row_path: str
    row_index: int
    cells: tuple[XbrlStatementCellV1, ...]


class XbrlStatementSurfaceV1(StructureModel):
    protocol: Literal["inline-statement-surface-v1"] = "inline-statement-surface-v1"
    parser_input_hash: str
    rows: tuple[XbrlStatementRowV1, ...]
    nil_fact_digests: tuple[str, ...] = Field(
        default=(), exclude_if=lambda value: not value
    )


class XbrlStatementStructureV1(StructureModel):
    protocol: Literal["arelle-statement-structure-v1"] = "arelle-statement-structure-v1"
    parser_input_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    relationships: tuple[XbrlStatementRelationshipV1, ...]
    roles: tuple[XbrlStatementRoleV1, ...]
    concepts: tuple[XbrlStatementConceptV1, ...]
    occurrences: tuple[XbrlFactOccurrenceV1, ...]
    surface_evidence: XbrlStatementSurfaceV1 | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @property
    def digest(self) -> str:
        return sha256_digest(self)


def statement_cell_columns(rows: tuple[XbrlStatementRowV1, ...]) -> dict[str, int]:
    """Resolve physical columns, including cells occupied by earlier row spans."""
    columns: dict[str, int] = {}
    occupied: dict[int, int] = {}
    for row in sorted(rows, key=lambda item: item.row_index):
        next_occupied = {
            column: remaining - 1
            for column, remaining in occupied.items()
            if remaining > 1
        }
        column = 0
        for cell in row.cells:
            while column in occupied:
                column += 1
            columns[cell.cell_path] = column
            if cell.rowspan > 1:
                for position in range(column, column + cell.colspan):
                    next_occupied[position] = cell.rowspan - 1
            column += cell.colspan
        occupied = next_occupied
    return columns


def statement_period_header(
    cell: XbrlStatementCellV1,
    row: XbrlStatementRowV1,
    period_ends: set[date],
) -> bool:
    """Require the visible row to contain only established period headings."""
    return _period_header_text(cell.text, period_ends) and all(
        not candidate.fact_digests
        and not candidate.nil_fact_digests
        and not candidate.nested_table
        and (
            not candidate.text.strip()
            or _period_header_text(candidate.text, period_ends)
        )
        for candidate in row.cells
        if not candidate.hidden
    )


def _period_header_text(text: str, period_ends: set[date]) -> bool:
    normalized = " ".join(text.strip().split())
    if period_ends and re.fullmatch(
        r"(?:(?:for (?:the )?|the ))?years? ended,?", normalized, re.IGNORECASE
    ):
        return True
    if normalized.isdigit() and len(normalized) == 4:
        return int(normalized) in {end.year for end in period_ends}
    for end in period_ends:
        if normalized == end.strftime("%B %d, %Y").replace(" 0", " "):
            return True
        month_day = re.escape(end.strftime("%B %d").replace(" 0", " "))
        if re.fullmatch(
            rf"(?:(?:for (?:the )?|the ))?years? ended {month_day},?",
            normalized,
            re.IGNORECASE,
        ):
            return True
    return False


def _hidden(element: ModelObject) -> bool:
    return any(
        getattr(item, "localName", None) == "hidden"
        or item.get("hidden") is not None
        or "display:none" in "".join(item.get("style", "").lower().split())
        or "visibility:hidden" in "".join(item.get("style", "").lower().split())
        for item in (element, *element.iterancestors())
    )


def _statement_surface(
    model: ModelXbrl,
    fact_digests: dict[int, str],
    parser_input_hash: str,
    hashes: dict[str, str],
) -> XbrlStatementSurfaceV1:
    facts = {
        fact: fact_digests[fact.objectIndex]
        for fact in model.facts
        if fact.objectIndex in fact_digests
    }
    tables = {
        (fact.modelDocument.filepath, table.getroottree().getpath(table)): table
        for fact in facts
        if (
            table := next(
                (item for item in fact.iterancestors() if item.localName == "table"),
                None,
            )
        )
        is not None
    }
    rows: list[XbrlStatementRowV1] = []
    total_cells = total_text = 0
    for (filename, table_path), table in sorted(tables.items()):
        for row_index, row in enumerate(
            item
            for item in table.iter()
            if getattr(item, "localName", None) == "tr"
            and next(
                (
                    parent
                    for parent in item.iterancestors()
                    if parent.localName == "table"
                ),
                None,
            )
            is table
        ):
            tree = row.getroottree()
            cells = []
            column = 0
            for cell in row:
                if getattr(cell, "localName", None) not in {"td", "th"}:
                    continue
                colspan, rowspan = (
                    int(cell.get("colspan", "1")),
                    int(cell.get("rowspan", "1")),
                )
                if not 1 <= colspan <= 1000 or not 1 <= rowspan <= 1000:
                    raise ValueError("statement surface has invalid cell spans")
                elements = tuple(cell.iter())
                contained = tuple(item for item in elements if item in facts)
                unmapped = []
                for element in elements:
                    if not any(
                        item in facts for item in (element, *element.iterancestors())
                    ):
                        text = " ".join((element.text or "").split())
                        if text:
                            unmapped.append((tree.getpath(element) + "/text()", text))
                    parent = element.getparent()
                    if element is not cell and not any(
                        item in facts for item in (parent, *parent.iterancestors())
                    ):
                        text = " ".join((element.tail or "").split())
                        if text:
                            unmapped.append((tree.getpath(element) + "/tail()", text))
                text = " ".join(" ".join(cell.itertext()).split())
                total_cells += 1
                total_text += len(text)
                if total_cells > 200_000 or total_text > 16_000_000:
                    raise ValueError("statement surface exceeds source evidence limit")
                cells.append(
                    XbrlStatementCellV1(
                        cell_path=tree.getpath(cell),
                        column_index=column,
                        colspan=colspan,
                        rowspan=rowspan,
                        text=text,
                        unmapped_text=tuple(unmapped),
                        fact_digests=tuple(sorted({facts[item] for item in contained})),
                        nil_fact_digests=tuple(
                            sorted(
                                {
                                    facts[item]
                                    for item in contained
                                    if item.get(
                                        "{http://www.w3.org/2001/XMLSchema-instance}nil"
                                    )
                                    in {"true", "1"}
                                }
                            )
                        ),
                        hidden=_hidden(cell),
                        nested_table=any(
                            getattr(item, "localName", None) == "table"
                            for item in elements
                        ),
                    )
                )
                column += colspan
            if len(rows) >= 50_000:
                raise ValueError("statement surface exceeds row limit")
            rows.append(
                XbrlStatementRowV1(
                    document_name=Path(filename).name,
                    document_hash=hashes[filename],
                    table_path=table_path,
                    row_path=tree.getpath(row),
                    row_index=row_index,
                    cells=tuple(cells),
                )
            )
    return XbrlStatementSurfaceV1(
        parser_input_hash=parser_input_hash,
        rows=tuple(rows),
        nil_fact_digests=tuple(
            sorted(
                {
                    digest
                    for fact, digest in facts.items()
                    if fact.get("{http://www.w3.org/2001/XMLSchema-instance}nil")
                    in {"true", "1"}
                }
            )
        ),
    )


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
        XbrlConst.summationItem11,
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
        surface_evidence=_statement_surface(
            model, fact_digests, parser_input_hash, hashes
        ),
    )
