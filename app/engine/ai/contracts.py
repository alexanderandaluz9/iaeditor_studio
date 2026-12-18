"""Base contracts for future local AI analyzers (Whisper, Silero VAD, MediaPipe)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class LocalAIAnalyzer(ABC):
    """Contract for local AI inference components."""

    model_id: str

    @abstractmethod
    def is_ready(self) -> bool:
        """Return True if the required local model weights are available."""

    @abstractmethod
    def analyze(self, input_path: Path, **kwargs: Any) -> dict[str, Any]:
        """Run local inference on the given media file."""
