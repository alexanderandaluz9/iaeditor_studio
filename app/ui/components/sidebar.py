"""Navigation sidebar component."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout


class Sidebar(QFrame):
    """Left navigation sidebar with AutoClip Studio branding."""

    page_selected = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("Sidebar")
        self.setFixedWidth(220)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 16)
        layout.setSpacing(6)

        logo = QLabel("AutoClip Studio")
        logo.setObjectName("SidebarLogo")
        subtitle = QLabel("Edición local con IA")
        subtitle.setObjectName("SidebarSubtitle")

        layout.addWidget(logo)
        layout.addWidget(subtitle)
        layout.addSpacing(18)

        self._buttons: dict[str, QPushButton] = {}
        nav_items = [
            ("home", "Inicio"),
            ("new_project", "Nuevo proyecto"),
            ("projects", "Mis proyectos"),
            ("models", "Modelos de IA"),
            ("settings", "Configuración"),
        ]

        for key, label in nav_items:
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.clicked.connect(lambda _checked=False, k=key: self.page_selected.emit(k))
            layout.addWidget(btn)
            self._buttons[key] = btn

        layout.addStretch()

        version = QLabel("v0.1.0 • Local")
        version.setObjectName("MutedText")
        layout.addWidget(version)

        self.set_active("home")

    def set_active(self, page_key: str) -> None:
        for key, btn in self._buttons.items():
            btn.setProperty("active", key == page_key)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
