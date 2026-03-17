"""Derived indicator KPIs for helpdesk reporting."""
from typing import Any, Dict, Optional

import pandas as pd

from .base import BaseKPI, KPIRegistry, KPIResult


class TicketAgeKPI(BaseKPI):
    """Calculate average ticket age (time since creation)."""

    @property
    def name(self) -> str:
        return "Average Ticket Age"

    @property
    def unit(self) -> str:
        return "hours"

    @property
    def category(self) -> str:
        return "derived"

    @property
    def description(self) -> str:
        return "Average time since ticket creation (hours)"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate average ticket age."""
        df = data.get_tickets()
        from datetime import datetime
        
        now = datetime.now()
        df_copy = df.copy()
        df_copy["age_hours"] = (now - df_copy["created_at"]).dt.total_seconds() / 3600
        
        avg_age = df_copy["age_hours"].mean()
        
        return KPIResult(
            name=self.name,
            value=avg_age,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "min_age_hours": df_copy["age_hours"].min(),
                "max_age_hours": df_copy["age_hours"].max(),
                "median_age_hours": df_copy["age_hours"].median(),
            },
        )


class ResolutionTimeKPI(BaseKPI):
    """Calculate average resolution time for closed tickets."""

    @property
    def name(self) -> str:
        return "Average Resolution Time"

    @property
    def unit(self) -> str:
        return "hours"

    @property
    def category(self) -> str:
        return "derived"

    @property
    def description(self) -> str:
        return "Average time to close tickets (hours)"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate average resolution time."""
        df = data.get_closed_tickets()
        
        if len(df) == 0:
            return KPIResult(
                name=self.name,
                value=0,
                unit=self.unit,
                category=self.category,
                description=self.description,
                details={"count": 0},
            )
        
        df_copy = df.copy()
        df_copy["resolution_hours"] = (
            df_copy["closed_at"] - df_copy["created_at"]
        ).dt.total_seconds() / 3600
        
        avg_resolution = df_copy["resolution_hours"].mean()
        
        return KPIResult(
            name=self.name,
            value=avg_resolution,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "min_hours": df_copy["resolution_hours"].min(),
                "max_hours": df_copy["resolution_hours"].max(),
                "median_hours": df_copy["resolution_hours"].median(),
                "count": len(df),
            },
        )


class DaysOpenKPI(BaseKPI):
    """Calculate average days open for currently open tickets."""

    @property
    def name(self) -> str:
        return "Average Days Open"

    @property
    def unit(self) -> str:
        return "days"

    @property
    def category(self) -> str:
        return "derived"

    @property
    def description(self) -> str:
        return "Average number of days open tickets have been pending"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate average days open for open tickets."""
        df = data.get_open_tickets()
        
        if len(df) == 0:
            return KPIResult(
                name=self.name,
                value=0,
                unit=self.unit,
                category=self.category,
                description=self.description,
                details={"count": 0},
            )
        
        from datetime import datetime
        now = datetime.now()
        
        df_copy = df.copy()
        df_copy["days_open"] = (now - df_copy["created_at"]).dt.total_seconds() / 86400
        
        avg_days = df_copy["days_open"].mean()
        
        return KPIResult(
            name=self.name,
            value=avg_days,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "min_days": df_copy["days_open"].min(),
                "max_days": df_copy["days_open"].max(),
                "median_days": df_copy["days_open"].median(),
                "count": len(df),
            },
        )


# Register all derived indicator KPIs
def register_kpis():
    """Register all derived indicator KPIs."""
    KPIRegistry.register("ticket_age", TicketAgeKPI())
    KPIRegistry.register("resolution_time", ResolutionTimeKPI())
    KPIRegistry.register("days_open", DaysOpenKPI())
