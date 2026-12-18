"""JSON persistence for AutoClip Studio projects."""

from __future__ import annotations

import json
from pathlib import Path

from app.core.exceptions import ProjectStorageError
from app.core.logger import get_logger
from app.engine.project import Project

logger = get_logger("infrastructure.storage")


class ProjectStore:
    """Manages project directories and project.json files."""

    PROJECT_FILENAME = "project.json"

    def __init__(self, projects_root: Path) -> None:
        self.projects_root = projects_root
        self.projects_root.mkdir(parents=True, exist_ok=True)

    def prepare_workspace(self, project: Project) -> Path:
        """Create isolated working subdirectories for a project."""
        work_dir = Path(project.working_dir)
        try:
            work_dir.mkdir(parents=True, exist_ok=True)
            for sub in ("intermediate", "audio", "renders", "exports"):
                (work_dir / sub).mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ProjectStorageError(
                f"No se pudo crear el directorio de trabajo del proyecto: {exc}"
            ) from exc
        return work_dir

    def save(self, project: Project) -> Path:
        """Persist project metadata and state to project.json."""
        work_dir = self.prepare_workspace(project)
        project_file = work_dir / self.PROJECT_FILENAME
        try:
            project_file.write_text(
                json.dumps(project.to_dict(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            logger.info("Proyecto guardado: %s", project_file)
            return project_file
        except OSError as exc:
            raise ProjectStorageError(
                f"No se pudo guardar el proyecto {project.project_id}: {exc}"
            ) from exc

    def load(self, project_dir: Path) -> Project:
        """Load a project from its project.json file."""
        project_file = project_dir / self.PROJECT_FILENAME
        if not project_file.exists():
            raise ProjectStorageError(
                f"No se encontró {self.PROJECT_FILENAME} en {project_dir}"
            )
        try:
            raw = json.loads(project_file.read_text(encoding="utf-8"))
            return Project.from_dict(raw)
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise ProjectStorageError(
                f"Error al leer el proyecto en {project_file}: {exc}"
            ) from exc

    def list_projects(self) -> list[Project]:
        """Return all valid projects ordered by creation date (newest first)."""
        projects: list[Project] = []
        if not self.projects_root.exists():
            return projects

        for entry in self.projects_root.iterdir():
            if entry.is_dir() and (entry / self.PROJECT_FILENAME).exists():
                try:
                    projects.append(self.load(entry))
                except ProjectStorageError as exc:
                    logger.warning("Proyecto omitido (%s): %s", entry.name, exc)

        projects.sort(key=lambda p: p.created_at, reverse=True)
        return projects
