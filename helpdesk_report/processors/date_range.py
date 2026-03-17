"""Processors module for date range and other processing."""
from datetime import datetime
from typing import Optional, Tuple, Union


def parse_date(date_str: str) -> Optional[datetime]:
    """Parse date string to datetime.

    Args:
        date_str: Date string in various formats

    Returns:
        datetime object or None
    """
    from dateutil import parser

    try:
        return parser.parse(date_str)
    except (ValueError, TypeError):
        return None


def validate_date_range(
    start_date: Optional[Union[str, datetime]],
    end_date: Optional[Union[str, datetime]],
) -> Tuple[Optional[datetime], Optional[datetime]]:
    """Validate and normalize date range.

    Args:
        start_date: Start date
        end_date: End date

    Returns:
        Tuple of (start_date, end_date) as datetime objects
    """
    if isinstance(start_date, str):
        start_date = parse_date(start_date)

    if isinstance(end_date, str):
        end_date = parse_date(end_date)

    if start_date and end_date and start_date > end_date:
        raise ValueError("Start date must be before end date")

    return start_date, end_date


def format_date_for_display(date: datetime, format_str: str = "%Y-%m-%d") -> str:
    """Format datetime for display.

    Args:
        date: datetime object
        format_str: Format string

    Returns:
        Formatted date string
    """
    if date is None:
        return "N/A"
    return date.strftime(format_str)
