"""The study period. Every step checks its dates here."""
from datetime import date

START = date(2023, 1, 1)
END = date(2025, 12, 31)


def check_date(text):
    """Turn YYYY-MM-DD into a date, or stop if it is outside the study period."""
    day = date.fromisoformat(text)
    if not START <= day <= END:
        raise ValueError(f"{text} is outside {START} to {END}")
    return day
