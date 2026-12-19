"""Main application window coordinating navigation and background workers."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QStackedWidget, QWidget

from app.core.config import AppConfig
from app.engine.project import Project
from app.infrastructure.gpu.detector import SystemCapabilities
from app.infrastructure.models.registry import LocalModelRegistry
from app.infrastructure.storage.project_store import ProjectStore
from app.ui.components.sidebar import Sidebar
from app.ui.pages.home_page import HomePage
from app.ui.pages.models_page import ModelsPage
from app.ui.pages.new_project_page import NewProjectPage
from app.ui.pages.processing_page import ProcessingPage
from app.ui.pages.projects_page import ProjectsPage
from app.ui.pages.settings_page import SettingsPage
from app.workers.processing_worker import ProcessingWorker, build_default_pipeline


class MainWindow(QMainWindow):
    """Primary desktop window for IAEDIT STUDIO."""

    def __init__(
        self,
        config: AppConfig,
        store: ProjectStore,
        model_registry: LocalModelRegistry,
        capabilities: SystemCapabilities,
    ) -> None:
        super().__init__()
        self.config = config
        self.store = store
        self.model_registry = model_registry
        self.capabilities = capabilities

        self._worker_thread: QThread | None = None
        self._worker: ProcessingWorker | None = None

        self.setWindowTitle(f"{config.app_name} — {config.app_version}")
        self.resize(1120, 720)
        self.setMinimumSize(920, 620)

        central = QWidget()
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.sidebar = Sidebar()
        self.stack = QStackedWidget()

        self.home_page = HomePage(store=store, model_registry=model_registry)
        self.new_project_page = NewProjectPage(store=store)
        self.processing_page = ProcessingPage()
        self.projects_page = ProjectsPage(store=store)
        self.models_page = ModelsPage(registry=model_registry)
        self.settings_page = SettingsPage(config=config, caps=capabilities)

        self._pages = {
            "home": self.home_page,
            "new_project": self.new_project_page,
            "processing": self.processing_page,
            "projects": self.projects_page,
            "models": self.models_page,
            "settings": self.settings_page,
        }
        for page in self._pages.values():
            self.stack.addWidget(page)

        root_layout.addWidget(self.sidebar)
        root_layout.addWidget(self.stack, stretch=1)
        self.setCentralWidget(central)

        self._connect_signals()
        self.navigate_to("home")

    def _connect_signals(self) -> None:
        self.sidebar.page_selected.connect(self.navigate_to)
        self.home_page.new_project_requested.connect(
            lambda: self.navigate_to("new_project")
        )
        self.home_page.video_dropped.connect(self._on_video_dropped)
        self.new_project_page.start_processing_requested.connect(
            self._start_processing
        )
        self.processing_page.cancel_requested.connect(self._cancel_processing)
        self.processing_page.back_home_requested.connect(
            lambda: self.navigate_to("home")
        )

    def navigate_to(self, page_key: str) -> None:
        if page_key not in self._pages:
            return
        if page_key == "home":
            self.home_page.refresh()
        elif page_key == "projects":
            self.projects_page.refresh()
        elif page_key == "models":
            self.models_page.refresh()

        self.stack.setCurrentWidget(self._pages[page_key])
        if page_key != "processing":
            self.sidebar.set_active(page_key)

    def _on_video_dropped(self, video_path: Path) -> None:
        self.navigate_to("new_project")
        self.new_project_page.set_video_file(video_path)

    def _start_processing(self, project: Project) -> None:
        pipeline = build_default_pipeline()
        stage_names = [(s.stage_id, s.stage_name) for s in pipeline.stages]
        self.processing_page.start_project(project, stage_names)
        self.navigate_to("processing")

        self._worker_thread = QThread(self)
        self._worker = ProcessingWorker(project=project, store=self.store)
        self._worker.moveToThread(self._worker_thread)

        self._worker_thread.started.connect(self._worker.run)
        self._worker.progress_updated.connect(self.processing_page.handle_progress)
        self._worker.log_emitted.connect(self.processing_page.append_log)
        self._worker.finished.connect(self._on_worker_finished)
        self._worker.cancelled.connect(self._on_worker_cancelled)
        self._worker.failed.connect(self._on_worker_failed)

        self._worker.finished.connect(self._worker_thread.quit)
        self._worker.cancelled.connect(self._worker_thread.quit)
        self._worker.failed.connect(self._worker_thread.quit)
        self._worker_thread.finished.connect(self._cleanup_worker)

        self._worker_thread.start()

    def _cancel_processing(self) -> None:
        if self._worker is not None:
            self._worker.request_cancel()

    def _on_worker_finished(self, project: Project) -> None:
        self.processing_page.mark_finished(project)

    def _on_worker_cancelled(self, _project: Project) -> None:
        self.processing_page.mark_cancelled()

    def _on_worker_failed(self, error_message: str, _project: Project) -> None:
        self.processing_page.mark_failed(error_message)

    def _cleanup_worker(self) -> None:
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None
        if self._worker_thread is not None:
            self._worker_thread.deleteLater()
            self._worker_thread = None
