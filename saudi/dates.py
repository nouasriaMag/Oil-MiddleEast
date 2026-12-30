"""The study period, and a check that a date is inside it."""
from datetime import date

START = date(2023, 1, 1)
END = date(2025, 12, 31)


def check_date(date_text):
    """Turn YYYY-MM-DD into a date, or stop if it is outside the study period."""
    day = date.fromisoformat(date_text)
    if day < START or day > END:
        raise ValueError(f"{date_text} is outside {START} to {END}")
    return day
