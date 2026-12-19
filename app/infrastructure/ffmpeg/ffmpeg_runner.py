"""Controlled FFmpeg subprocess runner with real-time progress and cancellation."""

from __future__ import annotations

import shutil
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path

from app.core.exceptions import MediaProcessingError, PipelineCancelledError
from app.core.logger import get_logger

logger = get_logger("infrastructure.ffmpeg")


def _drain_stream(stream, lines: list[str]) -> None:
    try:
        for line in stream:
            lines.append(line)
    except Exception:
        pass


def run_ffmpeg_command(
    args: list[str],
    cancel_event: threading.Event | None = None,
    timeout_seconds: int = 600,
    total_duration_seconds: float | None = None,
    on_progress: Callable[[int], None] | None = None,
) -> None:
    """Execute FFmpeg with argument list (no shell=True), draining pipes to prevent deadlocks."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise MediaProcessingError("FFmpeg no está disponible en el PATH del sistema.")

    progress_args = ["-progress", "pipe:1", "-nostats"] if on_progress else []
    cmd = [ffmpeg_bin, "-y", *progress_args, *args]
    logger.info("Ejecutando FFmpeg: %s", " ".join(cmd))

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
    except OSError as exc:
        raise MediaProcessingError(f"No se pudo iniciar FFmpeg: {exc}") from exc

    stderr_lines: list[str] = []
    stderr_thread = threading.Thread(
        target=_drain_stream,
        args=(process.stderr, stderr_lines),
        daemon=True,
    )
    stderr_thread.start()

    start_time = time.monotonic()
    last_percent = -1

    try:
        if process.stdout is not None:
            for raw_line in process.stdout:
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

                line = raw_line.strip()
                if on_progress and total_duration_seconds and total_duration_seconds > 0:
                    if line.startswith("out_time_us="):
                        val_str = line.split("=", 1)[1]
                        if val_str.isdigit():
                            current_sec = int(val_str) / 1_000_000.0
                            pct = max(0, min(99, int((current_sec / total_duration_seconds) * 100)))
                            if pct != last_percent:
                                last_percent = pct
                                on_progress(pct)
                    elif line == "progress=end" and last_percent < 100:
                        last_percent = 100
                        on_progress(100)
    finally:
        returncode = process.wait()
        stderr_thread.join(timeout=2)

    if cancel_event is not None and cancel_event.is_set():
        raise PipelineCancelledError("Operación de FFmpeg cancelada por el usuario.")

    if returncode != 0:
        stderr_text = "".join(stderr_lines[-20:]).strip()
        raise MediaProcessingError(
            f"FFmpeg finalizó con código {returncode}: {stderr_text}"
        )


def extract_audio_wav(
    input_video: Path,
    output_wav: Path,
    total_duration_seconds: float | None = None,
    cancel_event: threading.Event | None = None,
    on_progress: Callable[[int], None] | None = None,
) -> Path:
    """Extract 16kHz mono PCM WAV audio suitable for Faster-Whisper and Silero VAD."""
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    args = [
        "-i",
        str(input_video),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
        str(output_wav),
    ]
    run_ffmpeg_command(
        args,
        cancel_event=cancel_event,
        timeout_seconds=300,
        total_duration_seconds=total_duration_seconds,
        on_progress=on_progress,
    )
    return output_wav
