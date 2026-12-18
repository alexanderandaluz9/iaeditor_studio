"""Tests for FFprobe validation and GPU/system capability detection."""

from pathlib import Path

import pytest

from app.core.exceptions import ValidationError
from app.infrastructure.ffmpeg.ffprobe import probe_video
from app.infrastructure.gpu.detector import detect_system_capabilities


def test_probe_video_missing_file_raises_validation_error(tmp_path: Path) -> None:
    missing = tmp_path / "no_existe.mp4"
    with pytest.raises(ValidationError):
        probe_video(missing)


def test_detect_system_capabilities_returns_valid_snapshot() -> None:
    caps = detect_system_capabilities()
    assert isinstance(caps.ffmpeg_available, bool)
    assert isinstance(caps.ffprobe_available, bool)
    assert isinstance(caps.cuda_available, bool)
    assert isinstance(caps.nvenc_available, bool)
    assert caps.compute_device_label
