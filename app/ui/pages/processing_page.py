"""Processing page: live pipeline stages, progress bar, error reporting, and cancel."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.core.events import PipelineProgressEvent, StageStatus
from app.engine.project import Project


class ProcessingPage(QWidget):
    """Displays real-time non-blocking pipeline execution."""

    cancel_requested = Signal()
    back_home_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._stage_items: dict[str, QListWidgetItem] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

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
        self.status_label = QLabel("Estado: En espera")

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        summary_layout.addWidget(self.project_label)
        summary_layout.addWidget(self.video_label)
        summary_layout.addWidget(self.status_label)
        summary_layout.addWidget(self.progress_bar)
        layout.addWidget(summary_card)

        stages_card = QFrame()
        stages_card.setObjectName("Card")
        stages_layout = QVBoxLayout(stages_card)
        stages_layout.setContentsMargins(16, 16, 16, 16)
        stages_title = QLabel("Etapas del pipeline")
        stages_title.setObjectName("SectionTitle")
        self.stages_list = QListWidget()
        stages_layout.addWidget(stages_title)
        stages_layout.addWidget(self.stages_list)
        layout.addWidget(stages_card, stretch=1)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #F87171;")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        layout.addWidget(self.error_label)

        actions = QHBoxLayout()
        actions.addStretch()
        self.cancel_btn = QPushButton("Cancelar procesamiento")
        self.cancel_btn.setObjectName("DangerButton")
        self.cancel_btn.clicked.connect(self.cancel_requested.emit)

        self.done_btn = QPushButton("Volver al inicio")
        self.done_btn.setObjectName("SecondaryButton")
        self.done_btn.clicked.connect(self.back_home_requested.emit)
        self.done_btn.hide()

        actions.addWidget(self.cancel_btn)
        actions.addWidget(self.done_btn)
        layout.addLayout(actions)

    def start_project(self, project: Project, stage_names: list[tuple[str, str]]) -> None:
        self.project_label.setText(f"Proyecto: {project.name}")
        self.video_label.setText(f"Video: {project.source_video}")
        self.status_label.setText("Estado: Procesando...")
        self.progress_bar.setValue(0)
        self.error_label.hide()
        self.error_label.setText("")
        self.cancel_btn.setEnabled(True)
        self.cancel_btn.show()
        self.done_btn.hide()

        self.stages_list.clear()
        self._stage_items.clear()
        for stage_id, stage_name in stage_names:
            item = QListWidgetItem(f"[Pendiente] {stage_name}")
            self.stages_list.addItem(item)
            self._stage_items[stage_id] = item

    def handle_progress(self, event: PipelineProgressEvent) -> None:
        self.progress_bar.setValue(event.overall_progress)
        self.status_label.setText(f"Estado: {event.message}")

        prefix_map = {
            StageStatus.PENDING: "[Pendiente]",
            StageStatus.RUNNING: "[En curso]",
            StageStatus.COMPLETED: "[Completada]",
            StageStatus.SKIPPED: "[Pendiente v2]",
            StageStatus.FAILED: "[Error]",
            StageStatus.CANCELLED: "[Cancelada]",
        }
        item = self._stage_items.get(event.stage_id)
        if item is not None:
            item.setText(f"{prefix_map[event.status]} {event.stage_name}")

    def mark_finished(self, project: Project) -> None:
        self.progress_bar.setValue(100)
        self.status_label.setText(
            f"Estado: Completado. Carpeta de trabajo: {project.working_dir}"
        )
        self.cancel_btn.hide()
        self.done_btn.show()

    def mark_cancelled(self) -> None:
        self.status_label.setText("Estado: Procesamiento cancelado por el usuario.")
        self.cancel_btn.hide()
        self.done_btn.show()

    def mark_failed(self, error_message: str) -> None:
        self.status_label.setText("Estado: Error durante el procesamiento.")
        self.error_label.setText(f"Detalle del error: {error_message}")
        self.error_label.show()
        self.cancel_btn.hide()
        self.done_btn.show()
