"""Tests for AppConfig and ProjectStore."""

from pathlib import Path

from app.core.config import AppConfig
from app.engine.project import EditingConfig, ProcessingStatus, Project
from app.infrastructure.storage.project_store import ProjectStore


def test_app_config_directories(tmp_path: Path) -> None:
    config = AppConfig(base_dir=tmp_path)
    config.ensure_directories()
    assert config.projects_dir.is_dir()
    assert config.models_dir.is_dir()
    assert config.logs_dir.is_dir()


def test_project_store_save_load_and_list(tmp_path: Path) -> None:
    store = ProjectStore(tmp_path / "projects")
    source_video = tmp_path / "sample.mp4"
    source_video.write_bytes(b"fake-video")

    editing = EditingConfig(
        title="Mi Video",
        context="Resumen técnico",
        output_format="vertical_9_16",
        editing_style="dynamic",
    )
    project = Project.create_new(
        projects_root=store.projects_root,
        source_video=source_video,
        editing_config=editing,
    )
    saved_file = store.save(project)
    assert saved_file.exists()

    loaded = store.load(Path(project.working_dir))
    assert loaded.project_id == project.project_id
    assert loaded.name == "Mi Video"
    assert loaded.status == ProcessingStatus.CREATED

    listed = store.list_projects()
    assert len(listed) == 1
    assert listed[0].project_id == project.project_id
