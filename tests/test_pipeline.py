"""Tests for ProcessingPipeline execution and cancellation."""

from pathlib import Path

import pytest

from app.core.events import PipelineProgressEvent
from app.core.exceptions import PipelineCancelledError
from app.engine.pipeline import PipelineContext, PipelineStage, ProcessingPipeline
from app.engine.project import EditingConfig, ProcessingStatus, Project


class _DummyStage(PipelineStage):
    def __init__(self, stage_id: str, cancel_on_run: bool = False) -> None:
        self.stage_id = stage_id
        self.stage_name = f"Stage {stage_id}"
        self.cancel_on_run = cancel_on_run

    def run(self, context: PipelineContext) -> None:
        if self.cancel_on_run:
            context.cancel_event.set()
            context.check_cancelled()
        context.data[self.stage_id] = True


def _make_project(tmp_path: Path) -> Project:
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"00")
    return Project.create_new(
        projects_root=tmp_path / "projects",
        source_video=video,
        editing_config=EditingConfig(
            title="Test",
            context="",
            output_format="vertical_9_16",
            editing_style="minimalist",
        ),
    )


def test_pipeline_executes_stages_and_emits_events(tmp_path: Path) -> None:
    project = _make_project(tmp_path)
    context = PipelineContext(project=project)
    events: list[PipelineProgressEvent] = []

    pipeline = ProcessingPipeline([_DummyStage("a"), _DummyStage("b")])
    pipeline.execute(context, on_progress=events.append)

    assert project.status == ProcessingStatus.COMPLETED
    assert context.data == {"a": True, "b": True}
    assert events[-1].overall_progress == 100


def test_pipeline_cancellation_updates_status(tmp_path: Path) -> None:
    project = _make_project(tmp_path)
    context = PipelineContext(project=project)

    pipeline = ProcessingPipeline([_DummyStage("a", cancel_on_run=True)])
    with pytest.raises(PipelineCancelledError):
        pipeline.execute(context)

    assert project.status == ProcessingStatus.CANCELLED
