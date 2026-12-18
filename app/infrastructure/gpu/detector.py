"""Detect NVIDIA GPU, VRAM, CUDA availability, FFmpeg, and NVENC support."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass

from app.core.logger import get_logger

logger = get_logger("infrastructure.gpu")


@dataclass(frozen=True)
class SystemCapabilities:
    """Snapshot of local multimedia and GPU capabilities."""

    has_nvidia_gpu: bool
    gpu_name: str | None
    vram_mb: int | None
    cuda_available: bool
    ffmpeg_available: bool
    ffprobe_available: bool
    nvenc_available: bool

    @property
    def compute_device_label(self) -> str:
        if self.cuda_available and self.gpu_name:
            return f"CUDA ({self.gpu_name})"
        if self.has_nvidia_gpu and self.gpu_name:
            return f"CPU (GPU detectada sin CUDA: {self.gpu_name})"
        return "CPU"


def _detect_nvidia_smi() -> tuple[bool, str | None, int | None]:
    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        return False, None, None

    try:
        result = subprocess.run(
            [
                nvidia_smi,
                "--query-gpu=name,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        if result.returncode != 0 or not result.stdout.strip():
            return False, None, None

        first_line = result.stdout.strip().splitlines()[0]
        parts = [p.strip() for p in first_line.split(",")]
        gpu_name = parts[0] if parts else None
        vram_mb = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
        return True, gpu_name, vram_mb
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return False, None, None


def _detect_cuda() -> bool:
    """Check CUDA availability without assuming it from GPU presence alone."""
    try:
        import torch  # type: ignore[import-not-found]

        return bool(torch.cuda.is_available())
    except ImportError:
        return False
    except Exception:
        return False


def _detect_nvenc(ffmpeg_bin: str | None) -> bool:
    if not ffmpeg_bin:
        return False
    try:
        result = subprocess.run(
            [ffmpeg_bin, "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        if result.returncode != 0:
            return False
        return "h264_nvenc" in result.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


def detect_system_capabilities() -> SystemCapabilities:
    """Probe local system for FFmpeg, FFprobe, NVIDIA GPU, CUDA, and NVENC."""
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    has_gpu, gpu_name, vram_mb = _detect_nvidia_smi()
    cuda_available = _detect_cuda()
    nvenc_available = _detect_nvenc(ffmpeg_bin)

    caps = SystemCapabilities(
        has_nvidia_gpu=has_gpu,
        gpu_name=gpu_name,
        vram_mb=vram_mb,
        cuda_available=cuda_available,
        ffmpeg_available=ffmpeg_bin is not None,
        ffprobe_available=ffprobe_bin is not None,
        nvenc_available=nvenc_available,
    )
    logger.info("Capacidades detectadas: %s", caps)
    return caps
