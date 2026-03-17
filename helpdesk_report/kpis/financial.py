"""Financial KPIs for helpdesk reporting."""
from typing import Any, Dict, Optional

from .base import BaseKPI, KPIRegistry, KPIResult


class CostPerTicketKPI(BaseKPI):
    """Calculate cost per ticket."""

    @property
    def name(self) -> str:
        return "Cost per Ticket"

    @property
    def unit(self) -> str:
        return "XAF"

    @property
    def category(self) -> str:
        return "financial"

    @property
    def description(self) -> str:
        return "Average cost to resolve each ticket"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate cost per ticket."""
        config = self.config.get("operational_costs", {})
        total_cost = config.get("total_operational_cost", 0)

        df = data.get_tickets()
        closed_tickets = len(df[df["is_closed"] == True])

        if closed_tickets == 0:
            return KPIResult(
                name=self.name,
                value=0,
                unit=self.unit,
                category=self.category,
                description=self.description,
                details={"total_cost": total_cost, "closed_tickets": 0},
            )

        cost_per_ticket = total_cost / closed_tickets

        return KPIResult(
            name=self.name,
            value=cost_per_ticket,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "total_cost": total_cost,
                "closed_tickets": closed_tickets,
                "cost_per_ticket": cost_per_ticket,
            },
        )


class ROIKPI(BaseKPI):
    """Calculate return on investment."""

    @property
    def name(self) -> str:
        return "ROI"

    @property
    def unit(self) -> str:
        return "percentage"

    @property
    def category(self) -> str:
        return "financial"

    @property
    def description(self) -> str:
        return "Return on investment for helpdesk operations"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate ROI."""
        config = self.config.get("operational_costs", {})
        total_cost = config.get("total_operational_cost", 0)
        total_benefits = config.get("total_benefits", 0)

        if total_cost == 0:
            return KPIResult(
                name=self.name,
                value=0,
                unit=self.unit,
                category=self.category,
                description=self.description,
                details={
                    "total_cost": total_cost,
                    "total_benefits": total_benefits,
                    "roi": 0,
                },
            )

        roi = ((total_benefits - total_cost) / total_cost) * 100

        return KPIResult(
            name=self.name,
            value=roi,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "total_cost": total_cost,
                "total_benefits": total_benefits,
                "roi": roi,
            },
        )


# Register all financial KPIs
def register_kpis(config: Optional[Dict] = None):
    """Register all financial KPIs."""
    KPIRegistry.register(
        "cost_per_ticket",
        CostPerTicketKPI({"operational_costs": config or {}}),
    )
    KPIRegistry.register(
        "roi",
        ROIKPI({"operational_costs": config or {}}),
    )
