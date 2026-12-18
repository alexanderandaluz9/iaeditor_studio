"""Local AI model registry for managing future open-source models."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class ModelStatus(str, Enum):
    NOT_INSTALLED = "not_installed"
    READY = "ready"
    CORRUPTED = "corrupted"


@dataclass(frozen=True)
class ModelSpec:
    """Metadata and local storage contract for an AI model."""

    model_id: str
    display_name: str
    category: str
    description: str
    relative_path: str
    expected_sha256: str | None = None


DEFAULT_MODEL_SPECS: tuple[ModelSpec, ...] = (
    ModelSpec(
        model_id="faster-whisper-medium",
        display_name="Faster-Whisper (Medium)",
        category="Transcripción",
        description="Modelo local de transcripción multilingüe.",
        relative_path="faster-whisper/medium",
    ),
    ModelSpec(
        model_id="silero-vad",
        display_name="Silero VAD",
        category="Detección de voz",
        description="Detección rápida de actividad de voz y silencios.",
        relative_path="silero-vad/silero_vad.jit",
    ),
    ModelSpec(
        model_id="mediapipe-face",
        display_name="MediaPipe Face Landmarker",
        category="Análisis visual",
        description="Detección y seguimiento de rostros para reencuadre.",
        relative_path="mediapipe/face_landmarker.task",
    ),
)


class LocalModelRegistry:
    """Inspects and manages local AI model availability without network calls."""

    def __init__(self, models_dir: Path) -> None:
        self.models_dir = models_dir
        self.models_dir.mkdir(parents=True, exist_ok=True)

    def list_models(self) -> list[tuple[ModelSpec, ModelStatus]]:
        results: list[tuple[ModelSpec, ModelStatus]] = []
        for spec in DEFAULT_MODEL_SPECS:
            target = self.models_dir / spec.relative_path
            status = ModelStatus.READY if target.exists() else ModelStatus.NOT_INSTALLED
            results.append((spec, status))
        return results

    def get_model_path(self, model_id: str) -> Path | None:
        for spec in DEFAULT_MODEL_SPECS:
            if spec.model_id == model_id:
                return self.models_dir / spec.relative_path
        return None
