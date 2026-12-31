"""Assemble fiscal read results from an admitted projection."""

from __future__ import annotations

from .fiscal_read_contracts import (
    FiscalCellV1,
    FiscalDerivedCellV1,
    FiscalDisplayGraphV1,
    FiscalDisplayRowV1,
    FiscalMissingCellV1,
    FiscalQuarterColumnsV1,
    FiscalReadBindingV2,
    FiscalReadRequestV2,
    FiscalReadResultV2,
    FiscalReportedCellV1,
    FiscalSourceInspectionV1,
    FiscalTtmColumnsV1,
)
from .fiscal_release_contracts import FiscalPublishV2, FiscalReleaseManifestV2
from .fiscal_statement_contracts import FiscalProjectionResultV1
from .fiscal_statement_policy import fiscal_statement_policy
from .serialization import sha256_digest
from .source_errors import SnapshotError


def assemble_fiscal_result(
    request: FiscalReadRequestV2,
    manifest: FiscalReleaseManifestV2,
    approved: FiscalPublishV2,
    projection: FiscalProjectionResultV1,
    source_uses: tuple[FiscalSourceInspectionV1, ...],
) -> FiscalReadResultV2:
    """Serialize published numbers and provenance without recomputing finance."""
    roots = (
        projection.quarter_nodes
        if request.frequency == "quarter"
        else projection.ttm_nodes
    )
    columns = (
        FiscalQuarterColumnsV1(periods=projection.quarter_periods)
        if request.frequency == "quarter"
        else FiscalTtmColumnsV1(windows=projection.ttm_windows)
    )
    rows = []
    for policy in fiscal_statement_policy().rows:
        cells: list[FiscalCellV1] = []
        for node in roots:
            if node.row_id != policy.row_id:
                continue
            if node.availability == "reported" and node.value is not None:
                cells.append(
                    FiscalReportedCellV1(
                        node_id=node.node_id,
                        decimal=format(node.value, "f"),
                        source_observation_ids=node.source_observation_ids,
                    )
                )
            elif node.availability == "derived" and node.value is not None:
                cells.append(
                    FiscalDerivedCellV1(
                        node_id=node.node_id, decimal=format(node.value, "f")
                    )
                )
            elif (
                node.availability in {"unavailable", "conflict"}
                and node.reason_code is not None
            ):
                cells.append(
                    FiscalMissingCellV1(
                        kind="conflict"
                        if node.availability == "conflict"
                        else "unavailable",
                        node_id=node.node_id,
                        reason_code=node.reason_code,
                    )
                )
            else:
                raise SnapshotError(
                    "FISCAL_RELEASE_INVALID",
                    "fiscal display node has incoherent availability",
                )
        rows.append(FiscalDisplayRowV1(row=policy, cells=tuple(cells)))
    node_map = {node.node_id: node for node in projection.nodes}
    selected = {node.node_id for node in roots}
    pending = list(selected)
    observation_ids: set[str] = set()
    while pending:
        node = node_map[pending.pop()]
        observation_ids.update(
            (*node.source_observation_ids, *node.verification_observation_ids)
        )
        observation_ids.update(item.observation_id for item in node.candidates)
        for identity in (
            *tuple(
                edge.input_id for edge in (*node.input_edges, *node.verification_edges)
            ),
            *node.verification_node_ids,
        ):
            if identity in node_map and identity not in selected:
                selected.add(identity)
                pending.append(identity)
            elif identity not in node_map:
                observation_ids.add(identity)
    result = FiscalReadResultV2(
        binding=FiscalReadBindingV2(
            manifest_digest=manifest.manifest_digest,
            approved=approved,
            projection_digest=sha256_digest(projection),
            scope=manifest.scope,
            cutoff_at=manifest.cutoff_at,
            columns=columns,
            selected_period_set_digest=sha256_digest(columns),
        ),
        rows=tuple(rows),
        evidence=FiscalDisplayGraphV1(
            nodes=tuple(node for node in projection.nodes if node.node_id in selected),
            observations=tuple(
                item
                for item in projection.source_observations
                if item.observation_id in observation_ids
            ),
            source_uses=source_uses,
            reconciliations=tuple(
                item
                for item in projection.reconciliations
                if set(item.input_node_ids).issubset(selected)
            ),
            cash_continuities=tuple(
                item
                for item in projection.cash_continuities
                if set(item.input_node_ids).issubset(selected)
            ),
        ),
    )
    return result
