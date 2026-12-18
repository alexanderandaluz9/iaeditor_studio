"""Home page: branding, new project CTA, drop zone, recent projects, and local models status."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.engine.project import Project
from app.infrastructure.models.registry import LocalModelRegistry, ModelStatus
from app.infrastructure.storage.project_store import ProjectStore
from app.ui.components.drop_zone import VideoDropZone


class HomePage(QWidget):
    """Landing dashboard for AutoClip Studio."""

    new_project_requested = Signal()
    video_dropped = Signal(Path)

    def __init__(self, store: ProjectStore, model_registry: LocalModelRegistry) -> None:
        super().__init__()
        self.store = store
        self.model_registry = model_registry

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("AutoClip Studio")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Producción automática de video en local. Sin servicios externos."
        )
        subtitle.setObjectName("MutedText")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        cta_btn = QPushButton("+ Nuevo proyecto")
        cta_btn.setObjectName("PrimaryButton")
        cta_btn.clicked.connect(self.new_project_requested.emit)

        header.addLayout(title_box)
        header.addStretch()
        header.addWidget(cta_btn)
        layout.addLayout(header)

        self.drop_zone = VideoDropZone()
        self.drop_zone.video_selected.connect(self.video_dropped.emit)
        layout.addWidget(self.drop_zone)

        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(16)

        recent_card = QFrame()
        recent_card.setObjectName("Card")
        recent_layout = QVBoxLayout(recent_card)
        recent_layout.setContentsMargins(16, 16, 16, 16)
        recent_title = QLabel("Proyectos recientes")
        recent_title.setObjectName("SectionTitle")
        self.recent_list = QListWidget()
        recent_layout.addWidget(recent_title)
        recent_layout.addWidget(self.recent_list)

        models_card = QFrame()
        models_card.setObjectName("Card")
        models_layout = QVBoxLayout(models_card)
        models_layout.setContentsMargins(16, 16, 16, 16)
        models_title = QLabel("Estado de modelos locales")
        models_title.setObjectName("SectionTitle")
        self.models_list = QListWidget()
        models_layout.addWidget(models_title)
        models_layout.addWidget(self.models_list)

        bottom_row.addWidget(recent_card, stretch=3)
        bottom_row.addWidget(models_card, stretch=2)
        layout.addLayout(bottom_row, stretch=1)

        self.refresh()

    def refresh(self) -> None:
        self.recent_list.clear()
        projects: list[Project] = self.store.list_projects()[:6]
        if not projects:
            item = QListWidgetItem("Aún no hay proyectos creados.")
            self.recent_list.addItem(item)
        else:
            for proj in projects:
                item = QListWidgetItem(
                    f"{proj.name}  •  {proj.status.value.upper()}"
                )
                self.recent_list.addItem(item)

        self.models_list.clear()
        for spec, status in self.model_registry.list_models():
            badge = "Listo" if status == ModelStatus.READY else "No instalado"
            self.models_list.addItem(f"{spec.display_name} — {badge}")
