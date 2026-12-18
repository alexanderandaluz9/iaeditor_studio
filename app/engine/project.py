"""Project domain models."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.infrastructure.ffmpeg.ffprobe import VideoMetadata


class ProcessingStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class EditingConfig:
    """User-selected editing and output configuration."""

    title: str
    context: str
    output_format: str
    editing_style: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EditingConfig:
        return cls(**data)


@dataclass
class Project:
    """Represents an AutoClip Studio editing project."""

    project_id: str
    name: str
    created_at: str
    source_video: str
    working_dir: str
    editing_config: EditingConfig
    metadata: VideoMetadata | None = None
    status: ProcessingStatus = ProcessingStatus.CREATED
    last_error: str | None = None
    artifacts: dict[str, str] = field(default_factory=dict)

    @classmethod
    def create_new(
        cls,
        projects_root: Path,
        source_video: Path,
        editing_config: EditingConfig,
        metadata: VideoMetadata | None = None,
    ) -> Project:
        project_id = uuid4().hex[:12]
        safe_name = "".join(
            ch if ch.isalnum() or ch in ("-", "_") else "_"
            for ch in editing_config.title.strip()
        ).strip("_") or "proyecto"
        working_dir = projects_root / f"{safe_name}_{project_id}"
        return cls(
            project_id=project_id,
            name=editing_config.title.strip() or source_video.stem,
            created_at=datetime.now(timezone.utc).isoformat(),
            source_video=str(source_video.resolve()),
            working_dir=str(working_dir.resolve()),
            editing_config=editing_config,
            metadata=metadata,
            status=ProcessingStatus.CREATED,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "name": self.name,
            "created_at": self.created_at,
            "source_video": self.source_video,
            "working_dir": self.working_dir,
            "editing_config": self.editing_config.to_dict(),
            "metadata": self.metadata.to_dict() if self.metadata else None,
            "status": self.status.value,
            "last_error": self.last_error,
            "artifacts": self.artifacts,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Project:
        raw_meta = data.get("metadata")
        return cls(
            project_id=data["project_id"],
            name=data["name"],
            created_at=data["created_at"],
            source_video=data["source_video"],
            working_dir=data["working_dir"],
            editing_config=EditingConfig.from_dict(data["editing_config"]),
            metadata=VideoMetadata.from_dict(raw_meta) if raw_meta else None,
            status=ProcessingStatus(data.get("status", ProcessingStatus.CREATED.value)),
            last_error=data.get("last_error"),
            artifacts=dict(data.get("artifacts", {})),
        )
