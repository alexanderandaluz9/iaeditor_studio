"""New Project page: video selection, metadata preview, context, format, and style."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.core.config import EDITING_STYLES, OUTPUT_FORMATS, SUPPORTED_VIDEO_EXTENSIONS
from app.core.exceptions import AutoClipError
from app.engine.project import EditingConfig, Project
from app.infrastructure.ffmpeg.ffprobe import VideoMetadata, probe_video
from app.infrastructure.storage.project_store import ProjectStore


class NewProjectPage(QWidget):
    """Form for configuring and launching a new video project."""

    start_processing_requested = Signal(object)  # Project

    def __init__(self, store: ProjectStore) -> None:
        super().__init__()
        self.store = store
        self._selected_video: Path | None = None
        self._metadata: VideoMetadata | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        title = QLabel("Nuevo proyecto")
        title.setObjectName("PageTitle")
        layout.addWidget(title)

        # Video selection card
        video_card = QFrame()
        video_card.setObjectName("Card")
        video_layout = QVBoxLayout(video_card)
        video_layout.setContentsMargins(16, 16, 16, 16)
        video_layout.setSpacing(10)

        row = QHBoxLayout()
        self.video_path_label = QLabel("Ningún video seleccionado")
        self.video_path_label.setObjectName("MutedText")
        pick_btn = QPushButton("Seleccionar video")
        pick_btn.setObjectName("SecondaryButton")
        pick_btn.clicked.connect(self._pick_video)
        row.addWidget(self.video_path_label, stretch=1)
        row.addWidget(pick_btn)
        video_layout.addLayout(row)

        self.meta_label = QLabel("Duración: —   |   Resolución: —   |   Tamaño: —")
        self.meta_label.setObjectName("MutedText")
        video_layout.addWidget(self.meta_label)
        layout.addWidget(video_card)

        # Configuration card
        form_card = QFrame()
        form_card.setObjectName("Card")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(16, 16, 16, 16)
        form_layout.setSpacing(10)

        form_layout.addWidget(QLabel("Título del proyecto"))
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Ej. Resumen podcast episodio 12")
        form_layout.addWidget(self.title_input)

        form_layout.addWidget(QLabel("Descripción o contexto del contenido"))
        self.context_input = QTextEdit()
        self.context_input.setPlaceholderText(
            "Describe brevemente de qué trata el video, público objetivo o tono deseado..."
        )
        self.context_input.setMaximumHeight(90)
        form_layout.addWidget(self.context_input)

        selectors_row = QHBoxLayout()
        selectors_row.setSpacing(14)

        format_box = QVBoxLayout()
        format_box.addWidget(QLabel("Formato de salida"))
        self.format_combo = QComboBox()
        for key, label in OUTPUT_FORMATS.items():
            self.format_combo.addItem(label, userData=key)
        format_box.addWidget(self.format_combo)

        style_box = QVBoxLayout()
        style_box.addWidget(QLabel("Estilo de edición"))
        self.style_combo = QComboBox()
        for key, info in EDITING_STYLES.items():
            self.style_combo.addItem(info["name"], userData=key)
        style_box.addWidget(self.style_combo)

        selectors_row.addLayout(format_box, stretch=1)
        selectors_row.addLayout(style_box, stretch=1)
        form_layout.addLayout(selectors_row)

        self.style_desc_label = QLabel("")
        self.style_desc_label.setObjectName("MutedText")
        self.style_combo.currentIndexChanged.connect(self._update_style_description)
        self._update_style_description()
        form_layout.addWidget(self.style_desc_label)

        layout.addWidget(form_card)

        actions = QHBoxLayout()
        actions.addStretch()
        self.process_btn = QPushButton("Crear y procesar")
        self.process_btn.setObjectName("PrimaryButton")
        self.process_btn.setEnabled(False)
        self.process_btn.clicked.connect(self._create_and_start)
        actions.addWidget(self.process_btn)
        layout.addLayout(actions)
        layout.addStretch()

    def set_video_file(self, video_path: Path) -> None:
        try:
            metadata = probe_video(video_path)
        except AutoClipError as exc:
            QMessageBox.warning(self, "Video no válido", str(exc))
            return

        self._selected_video = video_path
        self._metadata = metadata
        self.video_path_label.setText(metadata.file_name)
        self.meta_label.setText(
            f"Duración: {metadata.duration_label}   |   "
            f"Resolución: {metadata.resolution_label} ({metadata.fps} fps)   |   "
            f"Tamaño: {metadata.file_size_mb:.2f} MB"
        )
        if not self.title_input.text().strip():
            self.title_input.setText(video_path.stem)
        self.process_btn.setEnabled(True)

    def _pick_video(self) -> None:
        filters = "Videos (" + " ".join(f"*{ext}" for ext in SUPPORTED_VIDEO_EXTENSIONS) + ")"
        file_path, _ = QFileDialog.getOpenFileName(self, "Seleccionar video", "", filters)
        if file_path:
            self.set_video_file(Path(file_path))

    def _update_style_description(self) -> None:
        key = self.style_combo.currentData()
        if key in EDITING_STYLES:
            self.style_desc_label.setText(EDITING_STYLES[key]["description"])

    def _create_and_start(self) -> None:
        if self._selected_video is None:
            return
        title = self.title_input.text().strip() or self._selected_video.stem
        config = EditingConfig(
            title=title,
            context=self.context_input.toPlainText().strip(),
            output_format=str(self.format_combo.currentData()),
            editing_style=str(self.style_combo.currentData()),
        )
        project = Project.create_new(
            projects_root=self.store.projects_root,
            source_video=self._selected_video,
            editing_config=config,
            metadata=self._metadata,
        )
        self.store.save(project)
        self.start_processing_requested.emit(project)
