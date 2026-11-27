from datetime import datetime
from zoneinfo import ZoneInfo

TAIPEI = ZoneInfo("Asia/Taipei")


def source_time(value: object) -> datetime:
    """Read an ISO timestamp, interpreting unqualified CWA times in Taiwan."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime):
        raise ValueError("Expected an ISO datetime.")
    return value.replace(tzinfo=TAIPEI) if value.utcoffset() is None else value


def now() -> datetime:
    return datetime.now(TAIPEI)


def aware(value: datetime) -> datetime:
    """Treat a naive datetime as Taiwan time."""
    return value.replace(tzinfo=TAIPEI) if value.utcoffset() is None else value
