"""KPI base classes and registry."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class KPIResult:
    """Container for KPI calculation results."""

    name: str
    value: float
    unit: str
    category: str
    description: str
    rating: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    benchmark: Optional[Dict[str, float]] = None

    def format_value(self) -> str:
        """Format the value with its unit."""
        if self.unit == "percentage":
            return f"{self.value:.1f}%"
        elif self.unit == "hours":
            return f"{self.value:.1f} hours"
        elif self.unit == "tickets":
            return f"{int(self.value)} tickets"
        elif self.unit == "XAF":
            return f"{self.value:,.0f} XAF"
        else:
            return f"{self.value:.1f}"


class BaseKPI(ABC):
    """Abstract base class for all KPIs."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize KPI with optional configuration.

        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the KPI name."""
        pass

    @property
    @abstractmethod
    def unit(self) -> str:
        """Return the unit of measurement."""
        pass

    @property
    @abstractmethod
    def category(self) -> str:
        """Return the KPI category."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Return the KPI description."""
        pass

    @abstractmethod
    def calculate(self, data: Any) -> KPIResult:
        """Calculate the KPI value.

        Args:
            data: Data to calculate from (DataLoader or DataFrame)

        Returns:
            KPIResult containing the calculated value
        """
        pass

    def get_threshold_rating(
        self, value: float, thresholds: Dict[str, float]
    ) -> Optional[str]:
        """Determine rating based on thresholds.

        Args:
            value: The calculated value
            thresholds: Dictionary of threshold values

        Returns:
            Rating string or None
        """
        if "excellent" in thresholds and value >= thresholds["excellent"]:
            return "excellent"
        elif "good" in thresholds and value >= thresholds["good"]:
            return "good"
        elif "acceptable" in thresholds and value >= thresholds["acceptable"]:
            return "acceptable"
        elif "warning" in thresholds and value < thresholds["warning"]:
            return "warning"
        return "needs_attention"


class KPIRegistry:
    """Registry for managing available KPIs."""

    _kpis: Dict[str, BaseKPI] = {}

    @classmethod
    def register(cls, name: str, kpi: BaseKPI) -> None:
        """Register a KPI.

        Args:
            name: KPI name
            kpi: KPI instance
        """
        cls._kpis[name] = kpi

    @classmethod
    def get(cls, name: str) -> Optional[BaseKPI]:
        """Get a KPI by name.

        Args:
            name: KPI name

        Returns:
            KPI instance or None
        """
        return cls._kpis.get(name)

    @classmethod
    def get_all(cls) -> Dict[str, BaseKPI]:
        """Get all registered KPIs."""
        return cls._kpis.copy()

    @classmethod
    def get_by_category(cls, category: str) -> Dict[str, BaseKPI]:
        """Get all KPIs in a category."""
        return {
            name: kpi
            for name, kpi in cls._kpis.items()
            if kpi.category == category
        }

    @classmethod
    def list_kpis(cls) -> List[Dict[str, str]]:
        """List all available KPIs.

        Returns:
            List of KPI info dictionaries
        """
        return [
            {
                "name": kpi.name,
                "category": kpi.category,
                "description": kpi.description,
                "unit": kpi.unit,
            }
            for kpi in cls._kpis.values()
        ]
