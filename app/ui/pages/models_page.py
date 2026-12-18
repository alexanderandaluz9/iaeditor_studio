"""Local AI Models page."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QListWidget,
    QVBoxLayout,
    QWidget,
)

from app.infrastructure.models.registry import LocalModelRegistry, ModelStatus


class ModelsPage(QWidget):
    """Displays local AI model registry status and upcoming capabilities."""

    def __init__(self, registry: LocalModelRegistry) -> None:
        super().__init__()
        self.registry = registry

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        title = QLabel("Modelos de IA locales")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Los modelos se ejecutarán 100% en local. La descarga automática se habilitará en la siguiente etapa."
        )
        subtitle.setObjectName("MutedText")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        self.models_list = QListWidget()
        card_layout.addWidget(self.models_list)
        layout.addWidget(card, stretch=1)

        self.refresh()

    def refresh(self) -> None:
        self.models_list.clear()
        for spec, status in self.registry.list_models():
            badge = "Listo" if status == ModelStatus.READY else "No instalado"
            self.models_list.addItem(
                f"[{badge}] {spec.display_name} ({spec.category}) — {spec.description}"
            )
