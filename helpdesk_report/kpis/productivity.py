"""Productivity KPIs for helpdesk reporting."""
from typing import Any, Dict, List, Optional

import pandas as pd

from .base import BaseKPI, KPIRegistry, KPIResult


class TicketVolumeKPI(BaseKPI):
    """Calculate total ticket volume."""

    @property
    def name(self) -> str:
        return "Ticket Volume"

    @property
    def unit(self) -> str:
        return "tickets"

    @property
    def category(self) -> str:
        return "productivity"

    @property
    def description(self) -> str:
        return "Total number of tickets created in the reporting period"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate ticket volume."""
        df = data.get_tickets()
        total = len(df)

        return KPIResult(
            name=self.name,
            value=total,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "open": len(df[df["state"] != "Closed"]),
                "closed": len(df[df["state"] == "Closed"]),
            },
        )


class TicketsOpenedVsSolvedKPI(BaseKPI):
    """Calculate tickets opened vs solved ratio."""

    @property
    def name(self) -> str:
        return "Tickets Opened vs Solved"

    @property
    def unit(self) -> str:
        return "tickets"

    @property
    def category(self) -> str:
        return "productivity"

    @property
    def description(self) -> str:
        return "Difference between tickets opened and tickets solved"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate opened vs solved."""
        df = data.get_tickets()

        opened = len(df[df["created_at"].notna()])
        closed = len(df[df["is_closed"] == True])

        balance = opened - closed

        return KPIResult(
            name=self.name,
            value=balance,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "opened": opened,
                "solved": closed,
                "balance": balance,
            },
        )


class TicketDistributionKPI(BaseKPI):
    """Calculate ticket distribution by category."""

    def __init__(self, categories: Optional[Dict[str, List[str]]] = None, **kwargs):
        super().__init__(**kwargs)
        self.categories = categories or {}

    @property
    def name(self) -> str:
        return "Ticket Distribution"

    @property
    def unit(self) -> str:
        return "percentage"

    @property
    def category(self) -> str:
        return "productivity"

    @property
    def description(self) -> str:
        return "Percentage distribution of tickets by category"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate ticket distribution."""
        df = data.get_tickets()

        def categorize(subject: str) -> str:
            if pd.isna(subject):
                return "Other"
            subject_upper = str(subject).upper()
            for cat_name, keywords in self.categories.items():
                if any(kw.upper() in subject_upper for kw in keywords):
                    return cat_name
            return "Other"

        df_copy = df.copy()
        df_copy["category"] = df_copy["subject"].apply(categorize)

        total = len(df_copy)
        distribution = (
            df_copy.groupby("category").size().reset_index(name="count")
        )
        distribution["percentage"] = (distribution["count"] / total * 100).round(1)

        return KPIResult(
            name=self.name,
            value=total,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "total": total,
                "distribution": distribution.to_dict("records"),
            },
        )


class BacklogKPI(BaseKPI):
    """Calculate ticket backlog."""

    @property
    def name(self) -> str:
        return "Backlog"

    @property
    def unit(self) -> str:
        return "tickets"

    @property
    def category(self) -> str:
        return "productivity"

    @property
    def description(self) -> str:
        return "Number of unresolved tickets (open tickets minus resolved)"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate backlog."""
        df = data.get_tickets()

        total_open = len(df[df["state"] != "Closed"])
        closed_count = len(df[df["is_closed"] == True])

        backlog = total_open - closed_count

        return KPIResult(
            name=self.name,
            value=backlog,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "total_open": total_open,
                "closed": closed_count,
                "backlog": backlog,
            },
        )


class ClosedRateKPI(BaseKPI):
    """Calculate ticket closure rate."""

    @property
    def name(self) -> str:
        return "Closed Rate"

    @property
    def unit(self) -> str:
        return "percentage"

    @property
    def category(self) -> str:
        return "productivity"

    @property
    def description(self) -> str:
        return "Percentage of tickets that have been closed"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate closure rate."""
        df = data.get_tickets()

        total = len(df)
        closed = len(df[df["is_closed"] == True])

        rate = (closed / total * 100) if total > 0 else 0

        return KPIResult(
            name=self.name,
            value=rate,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "total": total,
                "closed": closed,
                "rate": rate,
            },
        )


class PendingRateKPI(BaseKPI):
    """Calculate pending ticket rate."""

    @property
    def name(self) -> str:
        return "Pending Rate"

    @property
    def unit(self) -> str:
        return "percentage"

    @property
    def category(self) -> str:
        return "productivity"

    @property
    def description(self) -> str:
        return "Percentage of tickets that are still pending"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate pending rate."""
        df = data.get_tickets()

        total = len(df)
        pending = len(df[df["state"] != "Closed"])

        rate = (pending / total * 100) if total > 0 else 0

        return KPIResult(
            name=self.name,
            value=rate,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "total": total,
                "pending": pending,
                "rate": rate,
            },
        )


# Register all productivity KPIs
def register_kpis(categories: Optional[Dict[str, List[str]]] = None):
    """Register all productivity KPIs."""
    KPIRegistry.register("ticket_volume", TicketVolumeKPI())
    KPIRegistry.register("tickets_opened_vs_solved", TicketsOpenedVsSolvedKPI())
    KPIRegistry.register(
        "ticket_distribution",
        TicketDistributionKPI(categories or {}),
    )
    KPIRegistry.register("backlog", BacklogKPI())
    KPIRegistry.register("closed_rate", ClosedRateKPI())
    KPIRegistry.register("pending_rate", PendingRateKPI())
