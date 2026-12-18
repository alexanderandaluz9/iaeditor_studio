"""Application bootstrap for AutoClip Studio."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.core.config import AppConfig
from app.core.logger import get_logger, setup_logging
from app.infrastructure.gpu.detector import detect_system_capabilities
from app.infrastructure.models.registry import LocalModelRegistry
from app.infrastructure.storage.project_store import ProjectStore
from app.ui.main_window import MainWindow
from app.ui.styles.theme import DARK_THEME_QSS


def main() -> int:
    config = AppConfig()
    config.ensure_directories()
    setup_logging(config.logs_dir)
    logger = get_logger("main")
    logger.info("Iniciando %s v%s", config.app_name, config.app_version)

    capabilities = detect_system_capabilities()
    store = ProjectStore(config.projects_dir)
    model_registry = LocalModelRegistry(config.models_dir)

    app = QApplication(sys.argv)
    app.setApplicationName(config.app_name)
    app.setStyleSheet(DARK_THEME_QSS)

    window = MainWindow(
        config=config,
        store=store,
        model_registry=model_registry,
        capabilities=capabilities,
    )
    window.show()
    return app.exec()
