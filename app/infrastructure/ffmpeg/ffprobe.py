"""Safe FFprobe wrapper for extracting structured video metadata."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from app.core.exceptions import MediaProcessingError, ValidationError
from app.core.logger import get_logger

logger = get_logger("infrastructure.ffprobe")


@dataclass(frozen=True)
class VideoMetadata:
    """Structured metadata extracted from a video file."""

    file_name: str
    file_path: str
    file_size_bytes: int
    duration_seconds: float
    width: int
    height: int
    fps: float
    video_codec: str
    audio_codec: str | None
    has_audio: bool

    @property
    def resolution_label(self) -> str:
        return f"{self.width}x{self.height}"

    @property
    def duration_label(self) -> str:
        total = max(0, int(round(self.duration_seconds)))
        hours, remainder = divmod(total, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"

    @property
    def file_size_mb(self) -> float:
        return self.file_size_bytes / (1024 * 1024)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> VideoMetadata:
        return cls(**data)


def _parse_fps(raw_rate: str | None) -> float:
    if not raw_rate or raw_rate in {"0/0", "0"}:
        return 0.0
    if "/" in raw_rate:
        num_str, den_str = raw_rate.split("/", maxsplit=1)
        try:
            num = float(num_str)
            den = float(den_str)
            return round(num / den, 3) if den != 0 else 0.0
        except ValueError:
            return 0.0
    try:
        return round(float(raw_rate), 3)
    except ValueError:
        return 0.0


def probe_video(video_path: Path, timeout_seconds: int = 20) -> VideoMetadata:
    """Run ffprobe on a video file and return structured VideoMetadata."""
    if not video_path.exists() or not video_path.is_file():
        raise ValidationError(f"El archivo de video no existe: {video_path}")

    ffprobe_bin = shutil.which("ffprobe")
    if not ffprobe_bin:
        raise MediaProcessingError(
            "FFprobe no está disponible en el PATH del sistema."
        )

    cmd = [
        ffprobe_bin,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise MediaProcessingError(
            f"FFprobe excedió el tiempo límite ({timeout_seconds}s)."
        ) from exc
    except OSError as exc:
        raise MediaProcessingError(f"No se pudo ejecutar FFprobe: {exc}") from exc

    if result.returncode != 0:
        stderr = result.stderr.strip() or "Error desconocido"
        raise MediaProcessingError(f"FFprobe falló al analizar el video: {stderr}")

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise MediaProcessingError("FFprobe devolvió una salida JSON inválida.") from exc

    streams = payload.get("streams", [])
    fmt = payload.get("format", {})

    video_stream = next(
        (s for s in streams if s.get("codec_type") == "video"),
        None,
    )
    if video_stream is None:
        raise ValidationError("El archivo seleccionado no contiene una pista de video válida.")

    audio_stream = next(
        (s for s in streams if s.get("codec_type") == "audio"),
        None,
    )

    duration_raw = fmt.get("duration") or video_stream.get("duration") or "0"
    try:
        duration_seconds = float(duration_raw)
    except (TypeError, ValueError):
        duration_seconds = 0.0

    size_raw = fmt.get("size")
    try:
        file_size_bytes = int(size_raw) if size_raw is not None else video_path.stat().st_size
    except (TypeError, ValueError):
        file_size_bytes = video_path.stat().st_size

    fps = _parse_fps(video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate"))

    metadata = VideoMetadata(
        file_name=video_path.name,
        file_path=str(video_path.resolve()),
        file_size_bytes=file_size_bytes,
        duration_seconds=duration_seconds,
        width=int(video_stream.get("width") or 0),
        height=int(video_stream.get("height") or 0),
        fps=fps,
        video_codec=str(video_stream.get("codec_name") or "unknown"),
        audio_codec=str(audio_stream.get("codec_name")) if audio_stream else None,
        has_audio=audio_stream is not None,
    )
    logger.info(
        "Video analizado: %s (%s, %.2fs)",
        metadata.file_name,
        metadata.resolution_label,
        metadata.duration_seconds,
    )
    return metadata
