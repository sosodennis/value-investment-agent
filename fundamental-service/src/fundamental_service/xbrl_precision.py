"""OIM numeric duplicate consistency using the pinned Arelle interval owner."""

from collections.abc import Iterable
import re
from decimal import (
    Context,
    Decimal,
    DecimalException,
    Inexact,
    ROUND_HALF_EVEN,
    Rounded,
    localcontext,
)

from arelle import ValidateXbrlCalcs


def reported_sum_issue(
    terms: Iterable[tuple[Decimal, str, Decimal]],
) -> str | None:
    """Check a source equation using one weighted half-unit per reported value."""
    values = tuple(terms)
    if not values or any(
        not value.is_finite()
        or not coefficient.is_finite()
        or decimals != "INF"
        and re.fullmatch(r"-?[0-9]+", decimals) is None
        for value, decimals, coefficient in values
    ):
        return "FACT_PRECISION_UNAVAILABLE"
    try:
        with localcontext(Context(prec=28, rounding=ROUND_HALF_EVEN)) as context:
            context.traps[Inexact] = True
            context.traps[Rounded] = True
            residual = sum(
                (value * coefficient for value, _, coefficient in values), Decimal(0)
            )
            tolerance = sum(
                (
                    Decimal(0)
                    if decimals == "INF"
                    else Decimal(5).scaleb(-int(decimals) - 1) * abs(coefficient)
                    for _, decimals, coefficient in values
                ),
                Decimal(0),
            )
            return None if abs(residual) <= tolerance else "FACT_RECONCILIATION_FAILED"
    except (DecimalException, OverflowError, ValueError):
        return "FACT_PRECISION_UNAVAILABLE"


def numeric_duplicate_issue(
    observations: Iterable[tuple[Decimal, int | None]],
) -> str | None:
    """Check the whole set before discarding any lower-precision observation."""
    values = tuple(observations)
    if len(values) < 2:
        return None
    if any(not value.is_finite() for value, _ in values):
        return "FACT_CONFLICT"
    if any(decimals is None for _, decimals in values):
        # The canonical contract cannot distinguish INF from missing precision.
        return (
            None
            if len({value for value, _ in values}) == 1
            else "FACT_PRECISION_UNAVAILABLE"
        )
    reported: dict[int, Decimal] = {}
    lower, upper = Decimal("-Infinity"), Decimal("Infinity")
    ValidateXbrlCalcs.init()
    try:
        with localcontext(
            Context(prec=28, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999)
        ) as context:
            context.traps[Inexact] = True
            context.traps[Rounded] = True
            for value, decimals in values:
                assert decimals is not None
                if decimals in reported and reported[decimals] != value:
                    return "FACT_CONFLICT"
                reported[decimals] = value
                start, end, _, _ = ValidateXbrlCalcs.rangeValue(value, decimals)
                lower, upper = max(lower, start), min(upper, end)
                if lower > upper:
                    return "FACT_CONFLICT"
    except (DecimalException, OverflowError, ValueError):
        return "FACT_PRECISION_UNAVAILABLE"
    return None
