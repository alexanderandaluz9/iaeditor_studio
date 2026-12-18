"""Typed event contracts for decoupling engine progress from UI updates."""

from __future__ import annotations

from dataclasses import dataclass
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
