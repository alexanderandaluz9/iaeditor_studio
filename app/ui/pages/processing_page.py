"""Processing page: live pipeline stages, progress, elapsed/ETA, real-time logs, and export actions."""

from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.core.events import PipelineLogEvent, PipelineProgressEvent, StageStatus
from app.engine.project import Project


def _format_duration(seconds: float) -> str:
    total = max(0, int(seconds))
    mins, secs = divmod(total, 60)
    hours, mins = divmod(mins, 60)
    if hours > 0:
        return f"{hours:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


class ProcessingPage(QWidget):
    """Displays real-time non-blocking pipeline execution."""

    cancel_requested = Signal()
    back_home_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._stage_items: dict[str, QListWidgetItem] = {}
        self._start_time: float = 0.0
        self._current_progress: int = 0
        self._output_mp4: Path | None = None

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._update_elapsed_time)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        title = QLabel("Procesamiento de proyecto")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        summary_card = QFrame()
        summary_card.setObjectName("Card")
        summary_layout = QVBoxLayout(summary_card)
        summary_layout.setContentsMargins(16, 16, 16, 16)
        summary_layout.setSpacing(8)

        self.project_label = QLabel("Proyecto: —")
        self.project_label.setObjectName("SectionTitle")
        self.video_label = QLabel("Video: —")
        self.video_label.setObjectName("MutedText")

        status_row = QHBoxLayout()
        self.status_label = QLabel("Estado: En espera")
        self.time_label = QLabel("Tiempo: 00:00  |  Restante: —")
        self.time_label.setObjectName("MutedText")
        status_row.addWidget(self.status_label, stretch=1)
        status_row.addWidget(self.time_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        summary_layout.addWidget(self.project_label)
        summary_layout.addWidget(self.video_label)
        summary_layout.addLayout(status_row)
        summary_layout.addWidget(self.progress_bar)
        layout.addWidget(summary_card)

        middle_row = QHBoxLayout()
        middle_row.setSpacing(14)

        stages_card = QFrame()
        stages_card.setObjectName("Card")
        stages_layout = QVBoxLayout(stages_card)
        stages_layout.setContentsMargins(16, 16, 16, 16)
        stages_title = QLabel("Etapas del pipeline")
        stages_title.setObjectName("SectionTitle")
        self.stages_list = QListWidget()
        stages_layout.addWidget(stages_title)
        stages_layout.addWidget(self.stages_list)

        logs_card = QFrame()
        logs_card.setObjectName("Card")
        logs_layout = QVBoxLayout(logs_card)
        logs_layout.setContentsMargins(16, 16, 16, 16)
        logs_title = QLabel("Registro de actividad")
        logs_title.setObjectName("SectionTitle")
        self.logs_view = QPlainTextEdit()
        self.logs_view.setReadOnly(True)
        logs_layout.addWidget(logs_title)
        logs_layout.addWidget(self.logs_view)

        middle_row.addWidget(stages_card, stretch=1)
        middle_row.addWidget(logs_card, stretch=1)
        layout.addLayout(middle_row, stretch=1)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #F87171;")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        layout.addWidget(self.error_label)

        actions = QHBoxLayout()
        actions.addStretch()

        self.open_video_btn = QPushButton("Abrir video")
        self.open_video_btn.setObjectName("PrimaryButton")
        self.open_video_btn.clicked.connect(self._open_video)
        self.open_video_btn.hide()

        self.open_folder_btn = QPushButton("Abrir carpeta de exportación")
        self.open_folder_btn.setObjectName("SecondaryButton")
        self.open_folder_btn.clicked.connect(self._open_folder)
        self.open_folder_btn.hide()

        self.cancel_btn = QPushButton("Cancelar procesamiento")
        self.cancel_btn.setObjectName("DangerButton")
        self.cancel_btn.clicked.connect(self.cancel_requested.emit)

        self.done_btn = QPushButton("Volver al inicio")
        self.done_btn.setObjectName("SecondaryButton")
        self.done_btn.clicked.connect(self.back_home_requested.emit)
        self.done_btn.hide()

        actions.addWidget(self.open_video_btn)
        actions.addWidget(self.open_folder_btn)
        actions.addWidget(self.cancel_btn)
        actions.addWidget(self.done_btn)
        layout.addLayout(actions)

    def start_project(self, project: Project, stage_names: list[tuple[str, str]]) -> None:
        self.project_label.setText(f"Proyecto: {project.name}")
        self.video_label.setText(f"Video: {project.source_video}")
        self.status_label.setText("Estado: Procesando...")
        self.time_label.setText("Tiempo: 00:00  |  Restante: —")
        self.progress_bar.setValue(0)
        self._current_progress = 0
        self._output_mp4 = None
        self._start_time = time.monotonic()
        self._timer.start()

        self.error_label.hide()
        self.error_label.setText("")
        self.logs_view.clear()
        self.open_video_btn.hide()
        self.open_folder_btn.hide()
        self.cancel_btn.setEnabled(True)
        self.cancel_btn.show()
        self.done_btn.hide()

        self.stages_list.clear()
        self._stage_items.clear()
        for stage_id, stage_name in stage_names:
            item = QListWidgetItem(f"[Pendiente] {stage_name}")
            self.stages_list.addItem(item)
            self._stage_items[stage_id] = item

    def _update_elapsed_time(self) -> None:
        elapsed = time.monotonic() - self._start_time
        eta_str = "—"
        if 5 <= self._current_progress < 100:
            total_est = elapsed / (self._current_progress / 100.0)
            eta_str = _format_duration(max(0.0, total_est - elapsed))
        self.time_label.setText(
            f"Tiempo: {_format_duration(elapsed)}  |  Restante: {eta_str}"
        )

    def handle_progress(self, event: PipelineProgressEvent) -> None:
        self._current_progress = event.overall_progress
        self.progress_bar.setValue(event.overall_progress)
        self.status_label.setText(f"Estado: {event.message}")

        prefix_map = {
            StageStatus.PENDING: "[Pendiente]",
            StageStatus.RUNNING: "[En curso]",
            StageStatus.COMPLETED: "[Completada]",
            StageStatus.SKIPPED: "[Omitida]",
            StageStatus.FAILED: "[Error]",
            StageStatus.CANCELLED: "[Cancelada]",
        }
        item = self._stage_items.get(event.stage_id)
        if item is not None:
            suffix = ""
            if event.status == StageStatus.RUNNING and event.stage_progress is not None:
                suffix = f" ({event.stage_progress}%)"
            elif event.duration_seconds is not None:
                suffix = f" ({event.duration_seconds:.1f}s)"
            item.setText(f"{prefix_map[event.status]} {event.stage_name}{suffix}")

    def append_log(self, event: PipelineLogEvent) -> None:
        self.logs_view.appendPlainText(event.format_line())

    def mark_finished(self, project: Project) -> None:
        self._timer.stop()
        self._update_elapsed_time()
        self.progress_bar.setValue(100)
        mp4 = project.artifacts.get("output_mp4")
        if mp4:
            self._output_mp4 = Path(mp4)
            self.status_label.setText(f"Estado: Completado — {mp4}")
            self.open_video_btn.show()
            self.open_folder_btn.show()
        else:
            self.status_label.setText(
                f"Estado: Completado. Carpeta: {project.working_dir}"
            )
        self.cancel_btn.hide()
        self.done_btn.show()

    def mark_cancelled(self) -> None:
        self._timer.stop()
        self.status_label.setText("Estado: Procesamiento cancelado por el usuario.")
        self.cancel_btn.hide()
        self.done_btn.show()

    def mark_failed(self, error_message: str) -> None:
        self._timer.stop()
        self.status_label.setText("Estado: Error durante el procesamiento.")
        self.error_label.setText(f"Detalle del error: {error_message}")
        self.error_label.show()
        self.cancel_btn.hide()
        self.done_btn.show()

    def _open_video(self) -> None:
        if self._output_mp4 and self._output_mp4.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._output_mp4)))

    def _open_folder(self) -> None:
        if self._output_mp4 and self._output_mp4.parent.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._output_mp4.parent)))
