"""Controlled FFmpeg subprocess runner with cancellation support."""

from __future__ import annotations

import shutil
import subprocess
import threading
import time
from pathlib import Path

from app.core.exceptions import MediaProcessingError, PipelineCancelledError
from app.core.logger import get_logger

logger = get_logger("infrastructure.ffmpeg")


def run_ffmpeg_command(
    args: list[str],
    cancel_event: threading.Event | None = None,
    timeout_seconds: int = 300,
) -> None:
    """Execute FFmpeg with argument list (no shell=True) and cooperative cancellation."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise MediaProcessingError("FFmpeg no está disponible en el PATH del sistema.")

    cmd = [ffmpeg_bin, "-y", *args]
    logger.info("Ejecutando FFmpeg: %s", " ".join(cmd))

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:
        raise MediaProcessingError(f"No se pudo iniciar FFmpeg: {exc}") from exc

    start_time = time.monotonic()
    while process.poll() is None:
        if cancel_event is not None and cancel_event.is_set():
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
            raise PipelineCancelledError("Operación de FFmpeg cancelada por el usuario.")

        if time.monotonic() - start_time > timeout_seconds:
            process.terminate()
            raise MediaProcessingError(
                f"FFmpeg excedió el tiempo límite de {timeout_seconds} segundos."
            )
        time.sleep(0.1)

    _, stderr = process.communicate()
    if process.returncode != 0:
        raise MediaProcessingError(
            f"FFmpeg finalizó con código {process.returncode}: {stderr.strip()}"
        )


def generate_test_clip(
    input_video: Path,
    output_video: Path,
    duration_seconds: int = 3,
    cancel_event: threading.Event | None = None,
) -> Path:
    """Create a short, non-destructive test clip in the project workspace."""
    output_video.parent.mkdir(parents=True, exist_ok=True)
    args = [
        "-i",
        str(input_video),
        "-t",
        str(duration_seconds),
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-c:a",
        "aac",
        str(output_video),
    ]
    run_ffmpeg_command(args, cancel_event=cancel_event, timeout_seconds=120)
    return output_video
