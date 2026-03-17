"""Data loader module for reading and processing helpdesk data (CSV/Excel)."""
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd
from dateutil import parser as date_parser

logger = logging.getLogger(__name__)

COLUMN_MAPPING = {
    "ID Externe": "id",
    "Number": "ticket_number",
    "Subject": "subject",
    "Email": "email",
    "Phone": "phone",
    "Priority": "priority",
    "Assign To/Nom": "assignee",
    "Claimer/Nom": "requester",
    "Claimer/Nom de la société": "requester_company",
    "Created on": "created_at",
    "Close Date": "closed_at",
    "State": "state",
    "Is Ticket Closed ?": "is_closed",
    "Remaining Hours to live": "remaining_hours",
    "Description": "description",
    "Total Hours Spent": "hours_spent",
}


class DataLoader:
    """Load and process helpdesk data from CSV or Excel files."""

    def __init__(self, data_path: Union[str, Path]):
        """Initialize the data loader.

        Args:
            data_path: Path to the CSV or Excel file
        """
        self.data_path = Path(data_path)
        self.df: Optional[pd.DataFrame] = None
        self.raw_df: Optional[pd.DataFrame] = None
        self._load_data()

    def _load_data(self) -> None:
        """Load and preprocess the data based on file extension."""
        try:
            file_ext = self.data_path.suffix.lower()

            if file_ext in [".xlsx", ".xls"]:
                logger.info(f"Loading Excel file: {self.data_path}")
                self.raw_df = pd.read_excel(
                    self.data_path,
                    engine="openpyxl" if file_ext == ".xlsx" else "xlrd",
                    dtype=str,
                    keep_default_na=False,
                )
            elif file_ext == ".csv":
                logger.info(f"Loading CSV file: {self.data_path}")
                self.raw_df = pd.read_csv(
                    self.data_path,
                    delimiter=";",
                    encoding="latin-1",
                    dtype=str,
                    keep_default_na=False,
                )
            else:
                raise ValueError(f"Unsupported file format: {file_ext}")

            self._map_columns()
            self._convert_types()
            logger.info(f"Loaded {len(self.df)} tickets from {self.data_path}")
        except Exception as e:
            logger.error(f"Failed to load data: {e}")
            raise

    def _map_columns(self) -> None:
        """Map original column names to standard field names."""
        available_mappings = {}
        for orig_col, std_col in COLUMN_MAPPING.items():
            if orig_col in self.raw_df.columns:
                available_mappings[orig_col] = std_col

        self.df = self.raw_df.rename(columns=available_mappings)

    def _convert_types(self) -> None:
        """Convert data types for appropriate fields."""
        if "created_at" in self.df.columns:
            self.df["created_at"] = pd.to_datetime(
                self.df["created_at"], errors="coerce"
            )

        if "closed_at" in self.df.columns:
            self.df["closed_at"] = pd.to_datetime(
                self.df["closed_at"], errors="coerce"
            )

        if "hours_spent" in self.df.columns:
            self.df["hours_spent"] = pd.to_numeric(
                self.df["hours_spent"].str.replace(",", "."),
                errors="coerce"
            ).fillna(0)

        if "remaining_hours" in self.df.columns:
            self.df["remaining_hours"] = pd.to_numeric(
                self.df["remaining_hours"].str.replace(",", "."),
                errors="coerce"
            )

        if "is_closed" in self.df.columns:
            self.df["is_closed"] = self.df["is_closed"].str.upper() == "TRUE"

        if "state" in self.df.columns:
            self.df["state"] = self.df["state"].str.strip()

        self._calculate_hours_spent()

    def _calculate_business_hours(self, start: datetime, end: datetime) -> float:
        """Calculate business hours between two dates, excluding weekends.
        
        Args:
            start: Start datetime
            end: End datetime
            
        Returns:
            Number of business hours (only Mon-Fri, 24h/day)
        """
        if start is None or end is None:
            return 0
        
        total_hours = 0.0
        current = start
        
        while current < end:
            if current.weekday() < 5:
                next_day = min(current + pd.Timedelta(days=1), end)
                hours = (next_day - current).total_seconds() / 3600
                total_hours += hours
                current = next_day
            else:
                current = current + pd.Timedelta(days=1)
        
        return max(0, total_hours)

    def _calculate_hours_spent(self) -> None:
        """Calculate hours spent from Close Date - Created On for tickets with 0 or missing hours_spent.
        Only counts business hours (Mon-Fri), excluding weekends.
        """
        if "hours_spent" not in self.df.columns:
            return

        mask = (self.df["hours_spent"] == 0) | (self.df["hours_spent"].isna())
        has_both_dates = self.df["created_at"].notna() & self.df["closed_at"].notna()
        
        calculate_mask = mask & has_both_dates
        
        if calculate_mask.any():
            business_hours = []
            for idx in self.df[calculate_mask].index:
                start = self.df.loc[idx, "created_at"]
                end = self.df.loc[idx, "closed_at"]
                hours = self._calculate_business_hours(start, end)
                business_hours.append(hours)
            
            self.df.loc[calculate_mask, "hours_spent"] = business_hours
            
            logger.info(
                f"Calculated business hours (excluding weekends) for {calculate_mask.sum()} tickets "
                f"from Close Date - Created On"
            )

    def filter_by_date_range(
        self,
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        date_column: str = "created_at",
    ) -> "DataLoader":
        """Filter data by date range.

        Args:
            start_date: Start date (inclusive)
            end_date: End date (inclusive)
            date_column: Column to filter on

        Returns:
            New DataLoader with filtered data
        """
        filtered_df = self.df.copy()

        if start_date:
            if isinstance(start_date, str):
                start_date = pd.to_datetime(start_date)
            filtered_df = filtered_df[filtered_df[date_column] >= start_date]

        if end_date:
            if isinstance(end_date, str):
                end_date = pd.to_datetime(end_date)
            filtered_df = filtered_df[filtered_df[date_column] <= end_date]

        result = DataLoader.__new__(DataLoader)
        result.df = filtered_df
        result.raw_df = self.raw_df
        result.csv_path = self.csv_path
        logger.info(
            f"Filtered to {len(result.df)} tickets between {start_date} and {end_date}"
        )
        return result

    def get_tickets(self) -> pd.DataFrame:
        """Get all tickets as DataFrame."""
        return self.df.copy()

    def get_open_tickets(self) -> pd.DataFrame:
        """Get only open tickets."""
        return self.df[self.df["state"] != "Closed"].copy()

    def get_closed_tickets(self) -> pd.DataFrame:
        """Get only closed tickets."""
        return self.df[self.df["state"] == "Closed"].copy()

    def get_tickets_by_assignee(self) -> pd.DataFrame:
        """Get tickets grouped by assignee."""
        return self.df.groupby("assignee").agg(
            total_tickets=("ticket_number", "count"),
            total_hours=("hours_spent", "sum"),
            closed_tickets=("is_closed", "sum"),
        ).reset_index()

    def get_tickets_by_date(
        self, freq: str = "D", date_column: str = "created_at"
    ) -> pd.DataFrame:
        """Get ticket counts grouped by date.

        Args:
            freq: Frequency ('D'=day, 'W'=week, 'M'=month)
            date_column: Column to group by

        Returns:
            DataFrame with date and count
        """
        df = self.df.copy()
        df["date"] = df[date_column].dt.to_period(freq).astype(str)
        return df.groupby("date").size().reset_index(name="count")

    def get_tickets_by_category(self, categories: Dict[str, List[str]]) -> pd.DataFrame:
        """Get tickets grouped by category.

        Args:
            categories: Dictionary mapping category names to keywords

        Returns:
            DataFrame with category and count
        """
        def categorize(subject: str) -> str:
            if pd.isna(subject):
                return "Other"
            subject_upper = subject.upper()
            for cat_name, keywords in categories.items():
                if any(kw.upper() in subject_upper for kw in keywords):
                    return cat_name
            return "Other"

        df = self.df.copy()
        df["category"] = df["subject"].apply(categorize)
        return df.groupby("category").size().reset_index(name="count")

    def get_client_metrics(
        self, clients: List[str], text_column: str = "description"
    ) -> pd.DataFrame:
        """Extract client metrics from description text.

        Args:
            clients: List of client names to search for
            text_column: Column containing client references

        Returns:
            DataFrame with client metrics
        """
        results = []

        for _, row in self.df.iterrows():
            text = str(row.get(text_column, ""))
            subject = str(row.get("subject", ""))

            for client in clients:
                if client.upper() in text.upper() or client.upper() in subject.upper():
                    results.append(
                        {
                            "client": client,
                            "ticket_number": row.get("ticket_number"),
                            "hours_spent": row.get("hours_spent", 0),
                            "is_closed": row.get("is_closed", False),
                        }
                    )

        result_df = pd.DataFrame(results)
        if result_df.empty:
            return pd.DataFrame(
                columns=["client", "total_tickets", "closed_tickets", "total_hours"]
            )

        return (
            result_df.groupby("client")
            .agg(
                total_tickets=("ticket_number", "count"),
                closed_tickets=("is_closed", "sum"),
                total_hours=("hours_spent", "sum"),
            )
            .reset_index()
        )

    def get_summary_stats(self) -> Dict[str, Any]:
        """Get summary statistics for the dataset."""
        return {
            "total_tickets": len(self.df),
            "open_tickets": len(self.get_open_tickets()),
            "closed_tickets": len(self.get_closed_tickets()),
            "total_hours_spent": self.df["hours_spent"].sum(),
            "avg_hours_per_ticket": self.df["hours_spent"].mean(),
            "unique_assignees": self.df["assignee"].nunique(),
            "unique_requesters": self.df["requester"].nunique(),
            "date_range": {
                "min": self.df["created_at"].min(),
                "max": self.df["created_at"].max(),
            },
        }

    def validate(self) -> Tuple[bool, List[str]]:
        """Validate the loaded data.

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []

        if self.df is None or len(self.df) == 0:
            errors.append("No data loaded")
            return False, errors

        required_columns = ["ticket_number", "created_at", "state"]
        for col in required_columns:
            if col not in self.df.columns:
                errors.append(f"Missing required column: {col}")

        if self.df["created_at"].isna().any():
            errors.append("Some tickets have missing creation dates")

        if errors:
            return False, errors

        return True, []


def load_csv(
    csv_path: Union[str, Path],
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> DataLoader:
    """Convenience function to load CSV data.

    Args:
        csv_path: Path to CSV file
        start_date: Optional start date filter
        end_date: Optional end date filter

    Returns:
        DataLoader instance
    """
    loader = DataLoader(csv_path)

    if start_date or end_date:
        loader = loader.filter_by_date_range(start_date, end_date)

    return loader
