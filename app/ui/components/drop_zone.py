"""Drag-and-drop video import widget."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QFileDialog, QFrame, QLabel, QPushButton, QVBoxLayout

from app.core.config import SUPPORTED_VIDEO_EXTENSIONS


class VideoDropZone(QFrame):
    """Interactive drop zone for importing local video files."""

    video_selected = Signal(Path)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(150)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(8)

        title = QLabel("Arrastra un video aquí para comenzar")
        title.setObjectName("SectionTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        formats = ", ".join(ext.lstrip(".").upper() for ext in SUPPORTED_VIDEO_EXTENSIONS)
        hint = QLabel(f"Formatos compatibles: {formats}")
        hint.setObjectName("MutedText")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)

        browse_btn = QPushButton("Seleccionar archivo de video")
        browse_btn.setObjectName("SecondaryButton")
        browse_btn.clicked.connect(self._open_file_dialog)

        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addSpacing(4)
        layout.addWidget(browse_btn, alignment=Qt.AlignmentFlag.AlignCenter)

    def _open_file_dialog(self) -> None:
        filters = "Videos (" + " ".join(f"*{ext}" for ext in SUPPORTED_VIDEO_EXTENSIONS) + ")"
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar video",
            "",
            filters,
        )
        if file_path:
            self.video_selected.emit(Path(file_path))

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and Path(urls[0].toLocalFile()).suffix.lower() in SUPPORTED_VIDEO_EXTENSIONS:
                self.setProperty("dragOver", True)
                self.style().unpolish(self)
                self.style().polish(self)
                event.acceptProposedAction()
                return
        event.ignore()

    def dragLeaveEvent(self, event) -> None:
        self.setProperty("dragOver", False)
        self.style().unpolish(self)
        self.style().polish(self)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self.setProperty("dragOver", False)
        self.style().unpolish(self)
        self.style().polish(self)
        urls = event.mimeData().urls()
        if urls:
            path = Path(urls[0].toLocalFile())
            if path.suffix.lower() in SUPPORTED_VIDEO_EXTENSIONS:
                self.video_selected.emit(path)
                event.acceptProposedAction()
                return
        event.ignore()
