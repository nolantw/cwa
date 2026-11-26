from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Retrieved[T]:
    value: T
    retrieved_at: datetime


@dataclass(frozen=True, slots=True)
class Source:
    """Dataset identity, retrieval time, and timestamps supplied by CWA."""

    dataset_id: str
    retrieved_at: datetime
    issued_at: datetime | None = None
    updated_at: datetime | None = None
    observed_at: datetime | None = None
    stale: bool = False
    partial: bool = False
