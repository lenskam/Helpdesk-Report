"""Agent performance KPIs for helpdesk reporting."""
from typing import Any, Dict, List, Optional

import pandas as pd

from .base import BaseKPI, KPIRegistry, KPIResult


class AgentUtilizationKPI(BaseKPI):
    """Calculate agent utilization rate."""

    @property
    def name(self) -> str:
        return "Agent Utilization Rate"

    @property
    def unit(self) -> str:
        return "percentage"

    @property
    def category(self) -> str:
        return "agent_performance"

    @property
    def description(self) -> str:
        return "Percentage of time agents spend on support tasks"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate agent utilization."""
        df = data.get_tickets()

        total_hours = df["hours_spent"].sum()
        if total_hours == 0:
            return KPIResult(
                name=self.name,
                value=0,
                unit=self.unit,
                category=self.category,
                description=self.description,
                details={"total_hours": 0, "agent_count": 0},
            )

        agent_hours = df[df["assignee"].notna()].groupby("assignee")["hours_spent"].sum()

        utilization_data = []
        for assignee, hours in agent_hours.items():
            if assignee:
                utilization_data.append(
                    {
                        "assignee": assignee,
                        "hours": hours,
                        "percentage": (hours / total_hours * 100),
                    }
                )

        utilization_data.sort(key=lambda x: x["percentage"], reverse=True)

        return KPIResult(
            name=self.name,
            value=total_hours,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "total_hours": total_hours,
                "agent_count": len(agent_hours),
                "by_agent": utilization_data[:20],
            },
        )


class AverageHandleTimeKPI(BaseKPI):
    """Calculate average handle time per ticket."""

    @property
    def name(self) -> str:
        return "Average Handle Time"

    @property
    def unit(self) -> str:
        return "hours"

    @property
    def category(self) -> str:
        return "agent_performance"

    @property
    def description(self) -> str:
        return "Average time spent on each ticket"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate average handle time."""
        df = data.get_closed_tickets()

        if len(df) == 0:
            return KPIResult(
                name=self.name,
                value=0,
                unit=self.unit,
                category=self.category,
                description=self.description,
                details={"total_hours": 0, "ticket_count": 0},
            )

        total_hours = df["hours_spent"].sum()
        avg_hours = total_hours / len(df)

        return KPIResult(
            name=self.name,
            value=avg_hours,
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "total_hours": total_hours,
                "ticket_count": len(df),
                "avg_hours": avg_hours,
            },
        )


class TopAgentsByTicketsKPI(BaseKPI):
    """Get top agents by ticket count."""

    @property
    def name(self) -> str:
        return "Top Agents by Tickets"

    @property
    def unit(self) -> str:
        return "tickets"

    @property
    def category(self) -> str:
        return "agent_performance"

    @property
    def description(self) -> str:
        return "Agents with highest ticket volumes"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate top agents by tickets."""
        df = data.get_tickets()

        agent_stats = (
            df[df["assignee"].notna() & (df["assignee"] != "")]
            .groupby("assignee")
            .agg(
                total_tickets=("ticket_number", "count"),
                closed_tickets=("is_closed", "sum"),
                total_hours=("hours_spent", "sum"),
            )
            .reset_index()
        )

        agent_stats = agent_stats.sort_values("total_tickets", ascending=False)

        return KPIResult(
            name=self.name,
            value=len(agent_stats),
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "agents": agent_stats.head(20).to_dict("records"),
            },
        )


class TopAgentsByTimeKPI(BaseKPI):
    """Get top agents by time spent."""

    @property
    def name(self) -> str:
        return "Top Agents by Time"

    @property
    def unit(self) -> str:
        return "hours"

    @property
    def category(self) -> str:
        return "agent_performance"

    @property
    def description(self) -> str:
        return "Agents with highest time spent per ticket"

    def calculate(self, data: Any) -> KPIResult:
        """Calculate top agents by time."""
        df = data.get_tickets()

        agent_stats = (
            df[df["assignee"].notna() & (df["assignee"] != "")]
            .groupby("assignee")
            .agg(
                total_tickets=("ticket_number", "count"),
                total_hours=("hours_spent", "sum"),
            )
            .reset_index()
        )

        agent_stats["avg_hours_per_ticket"] = (
            agent_stats["total_hours"] / agent_stats["total_tickets"]
        )
        agent_stats = agent_stats.sort_values("total_hours", ascending=False)

        return KPIResult(
            name=self.name,
            value=agent_stats["total_hours"].sum(),
            unit=self.unit,
            category=self.category,
            description=self.description,
            details={
                "agents": agent_stats.head(20).to_dict("records"),
            },
        )


# Register all agent performance KPIs
def register_kpis():
    """Register all agent performance KPIs."""
    KPIRegistry.register("agent_utilization", AgentUtilizationKPI())
    KPIRegistry.register("average_handle_time", AverageHandleTimeKPI())
    KPIRegistry.register("top_agents_by_tickets", TopAgentsByTicketsKPI())
    KPIRegistry.register("top_agents_by_time", TopAgentsByTimeKPI())
