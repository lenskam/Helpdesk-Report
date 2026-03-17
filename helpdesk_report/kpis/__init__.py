"""KPI module for helpdesk reporting."""
from typing import Any, Dict, List, Optional

from .agent import register_kpis as register_agent_kpis
from .base import BaseKPI, KPIRegistry, KPIResult
from .financial import register_kpis as register_financial_kpis
from .productivity import register_kpis as register_productivity_kpis


def initialize_kpis(
    categories: Optional[Dict[str, List[str]]] = None,
    operational_costs: Optional[Dict] = None,
) -> None:
    """Initialize and register all KPIs.

    Args:
        categories: Category definitions for ticket classification
        operational_costs: Operational costs for financial KPIs
    """
    register_productivity_kpis(categories)
    register_agent_kpis()
    register_financial_kpis(operational_costs)


def calculate_all_kpis(data: Any) -> Dict[str, KPIResult]:
    """Calculate all registered KPIs.

    Args:
        data: DataLoader instance

    Returns:
        Dictionary of KPI name to KPIResult
    """
    results = {}
    for name, kpi in KPIRegistry.get_all().items():
        try:
            results[name] = kpi.calculate(data)
        except Exception as e:
            results[name] = KPIResult(
                name=name,
                value=0,
                unit="",
                category="error",
                description=f"Error calculating: {str(e)}",
            )
    return results


def get_kpis_by_category(category: str) -> Dict[str, BaseKPI]:
    """Get KPIs filtered by category.

    Args:
        category: Category name

    Returns:
        Dictionary of KPIs in the category
    """
    return KPIRegistry.get_by_category(category)


__all__ = [
    "BaseKPI",
    "KPIResult",
    "KPIRegistry",
    "initialize_kpis",
    "calculate_all_kpis",
    "get_kpis_by_category",
]
