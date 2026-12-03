"""Shared reported-history formulas; callers own eligibility and provenance."""

from decimal import Decimal


def operating_margin(operating_income: Decimal, revenue: Decimal) -> Decimal:
    return operating_income / revenue


def revenue_growth(revenue: Decimal, prior_revenue: Decimal) -> Decimal:
    return revenue / prior_revenue - Decimal(1)
