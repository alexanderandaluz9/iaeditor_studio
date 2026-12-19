"""Typed event contracts for decoupling engine progress and logs from UI updates."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class StageStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class PipelineProgressEvent:
    """Represents a progress update emitted by the processing pipeline."""

    stage_id: str
    stage_name: str
    status: StageStatus
    overall_progress: int  # 0..100
    message: str = ""
    stage_progress: int | None = None  # 0..100 when available
    duration_seconds: float | None = None


@dataclass(frozen=True)
class PipelineLogEvent:
    """Represents a real-time log entry emitted during pipeline execution."""

    message: str
    level: str = "INFO"
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))

    def format_line(self) -> str:
        return f"[{self.timestamp}] {self.message}"
