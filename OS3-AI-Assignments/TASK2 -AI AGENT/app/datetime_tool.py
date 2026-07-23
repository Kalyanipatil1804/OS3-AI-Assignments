"""
datetime_tool.py
-----------------
Implements the Current Date & Time tool.
Returns formatted date and/or time based on what the user asked for.
"""

from datetime import datetime
from typing import Dict


class DateTimeTool:
    """Provides the current date and time, nicely formatted."""

    def get_date(self) -> str:
        """Return today's date, e.g. '18 July 2026'."""
        return datetime.now().strftime("%d %B %Y")

    def get_time(self) -> str:
        """Return the current time, e.g. '09:45 PM'."""
        return datetime.now().strftime("%I:%M %p")

    def get_datetime(self) -> Dict[str, str]:
        """Return both date and time together."""
        now = datetime.now()
        return {
            "date": now.strftime("%d %B %Y"),
            "time": now.strftime("%I:%M %p"),
            "day_of_week": now.strftime("%A"),
        }
