"""Asynchronous Qt worker for executing the processing pipeline without blocking the UI."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from app.core.events import PipelineProgressEvent
from app.core.exceptions import PipelineCancelledError
from app.engine.editing.stages import (
    EditorialDecisionsStage,
    SceneAnalysisStage,
    TimelineGenerationStage,
)
from app.engine.media.stages import (
    MediaValidationStage,
    MetadataExtractionStage,
    TestProcessingStage,
)
from app.engine.pipeline import PipelineContext, ProcessingPipeline
from app.engine.project import Project
from app.engine.rendering.stages import ExportStage, RenderingStage
from app.engine.transcription.stages import (
    AudioExtractionStage,
    SilenceDetectionStage,
    TranscriptionStage,
)
from app.infrastructure.storage.project_store import ProjectStore


def build_default_pipeline() -> ProcessingPipeline:
    """Build the initial v1 pipeline with active media stages and future placeholders."""
    return ProcessingPipeline(
        stages=[
            MediaValidationStage(),
            MetadataExtractionStage(),
            TestProcessingStage(),
            AudioExtractionStage(),
            TranscriptionStage(),
            SilenceDetectionStage(),
            SceneAnalysisStage(),
            EditorialDecisionsStage(),
            TimelineGenerationStage(),
            RenderingStage(),
            ExportStage(),
        ]
    )


class ProcessingWorker(QObject):
    """Runs ProcessingPipeline inside a dedicated QThread."""

    progress_updated = Signal(object)  # PipelineProgressEvent
    finished = Signal(object)          # Project
    cancelled = Signal(object)         # Project
    failed = Signal(str, object)       # error_message, Project

    def __init__(self, project: Project, store: ProjectStore) -> None:
        super().__init__()
        self.project = project
        self.store = store
        self.context = PipelineContext(project=project)
        self.pipeline = build_default_pipeline()

    def request_cancel(self) -> None:
        """Signal cooperative cancellation to the running pipeline."""
        self.context.cancel_event.set()

    def run(self) -> None:
        """Execute the pipeline and persist project state."""
        try:
            self.store.prepare_workspace(self.project)
            self.pipeline.execute(self.context, on_progress=self._on_progress)
            self.store.save(self.project)
            self.finished.emit(self.project)
        except PipelineCancelledError:
            self.store.save(self.project)
            self.cancelled.emit(self.project)
        except Exception as exc:
            self.store.save(self.project)
            self.failed.emit(str(exc), self.project)

    def _on_progress(self, event: PipelineProgressEvent) -> None:
        self.progress_updated.emit(event)
