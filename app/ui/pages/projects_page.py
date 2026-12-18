"""Projects page: list of all saved projects."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.infrastructure.storage.project_store import ProjectStore


class ProjectsPage(QWidget):
    """Displays all projects stored in the local workspace."""

    def __init__(self, store: ProjectStore) -> None:
        super().__init__()
        self.store = store

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        title = QLabel("Mis proyectos")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(10)

        refresh_btn = QPushButton("Actualizar lista")
        refresh_btn.setObjectName("SecondaryButton")
        refresh_btn.clicked.connect(self.refresh)

        self.projects_list = QListWidget()
        card_layout.addWidget(refresh_btn)
        card_layout.addWidget(self.projects_list)
        layout.addWidget(card, stretch=1)

        self.refresh()

    def refresh(self) -> None:
        self.projects_list.clear()
        projects = self.store.list_projects()
        if not projects:
            self.projects_list.addItem(
                QListWidgetItem("No hay proyectos guardados todavía.")
            )
            return
        for proj in projects:
            meta = proj.metadata
            res = meta.resolution_label if meta else "—"
            dur = meta.duration_label if meta else "—"
            self.projects_list.addItem(
                f"{proj.name}  |  {proj.status.value.upper()}  |  {res}  |  {dur}"
            )
