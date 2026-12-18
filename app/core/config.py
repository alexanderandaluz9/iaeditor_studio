"""Application configuration and constants."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


SUPPORTED_VIDEO_EXTENSIONS: tuple[str, ...] = (
    ".mp4",
    ".mov",
    ".mkv",
    ".avi",
    ".webm",
    ".m4v",
)

OUTPUT_FORMATS: dict[str, str] = {
    "vertical_9_16": "Vertical 9:16 (TikTok / Reels / Shorts)",
    "horizontal_16_9": "Horizontal 16:9 (YouTube)",
    "square_1_1": "Cuadrado 1:1 (Feed)",
}

EDITING_STYLES: dict[str, dict[str, str]] = {
    "dynamic": {
        "name": "Dinámico",
        "description": "Cortes ágiles, ritmo alto y énfasis visual para retención.",
    },
    "professional": {
        "name": "Profesional",
        "description": "Transiciones limpias, ritmo equilibrado y enfoque corporativo.",
    },
    "minimalist": {
        "name": "Minimalista",
        "description": "Edición sutil, cortes naturales y mínima intervención visual.",
    },
}


@dataclass(frozen=True)
class AppConfig:
    """Immutable runtime configuration resolved relative to the project root."""

    app_name: str = "AutoClip Studio"
    app_version: str = "0.1.0"
    base_dir: Path = field(default_factory=lambda: Path(__file__).resolve().parents[2])

    @property
    def projects_dir(self) -> Path:
        return self.base_dir / "projects"

    @property
    def models_dir(self) -> Path:
        return self.base_dir / "models"

    @property
    def logs_dir(self) -> Path:
        return self.base_dir / "logs"

    @property
    def assets_dir(self) -> Path:
        return self.base_dir / "assets"

    def ensure_directories(self) -> None:
        """Create required runtime directories if they do not exist."""
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
