"""Settings and hardware diagnostics page."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from app.core.config import AppConfig
from app.infrastructure.gpu.detector import SystemCapabilities


class SettingsPage(QWidget):
    """Displays system capabilities (GPU, CUDA, FFmpeg, NVENC) and workspace paths."""

    def __init__(self, config: AppConfig, caps: SystemCapabilities) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        title = QLabel("Configuración y diagnóstico")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        hw_card = QFrame()
        hw_card.setObjectName("Card")
        hw_layout = QVBoxLayout(hw_card)
        hw_layout.setContentsMargins(16, 16, 16, 16)
        hw_layout.setSpacing(6)

        hw_title = QLabel("Hardware y aceleración")
        hw_title.setObjectName("SectionTitle")
        hw_layout.addWidget(hw_title)

        vram = f"{caps.vram_mb} MB" if caps.vram_mb else "N/D"
        hw_layout.addWidget(QLabel(f"Dispositivo de cómputo: {caps.compute_device_label}"))
        hw_layout.addWidget(QLabel(f"GPU NVIDIA detectada: {'Sí' if caps.has_nvidia_gpu else 'No'}"))
        hw_layout.addWidget(QLabel(f"VRAM total: {vram}"))
        hw_layout.addWidget(QLabel(f"CUDA disponible (PyTorch): {'Sí' if caps.cuda_available else 'No'}"))
        hw_layout.addWidget(QLabel(f"FFmpeg disponible: {'Sí' if caps.ffmpeg_available else 'No'}"))
        hw_layout.addWidget(QLabel(f"FFprobe disponible: {'Sí' if caps.ffprobe_available else 'No'}"))
        hw_layout.addWidget(QLabel(f"NVENC disponible: {'Sí' if caps.nvenc_available else 'No'}"))
        layout.addWidget(hw_card)

        paths_card = QFrame()
        paths_card.setObjectName("Card")
        paths_layout = QVBoxLayout(paths_card)
        paths_layout.setContentsMargins(16, 16, 16, 16)
        paths_layout.setSpacing(6)

        paths_title = QLabel("Rutas locales")
        paths_title.setObjectName("SectionTitle")
        paths_layout.addWidget(paths_title)
        paths_layout.addWidget(QLabel(f"Proyectos: {config.projects_dir}"))
        paths_layout.addWidget(QLabel(f"Modelos: {config.models_dir}"))
        paths_layout.addWidget(QLabel(f"Logs: {config.logs_dir}"))
        layout.addWidget(paths_card)

        layout.addStretch()
