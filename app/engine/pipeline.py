"""Modular processing pipeline with cooperative cancellation and progress events."""

from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from app.core.events import PipelineProgressEvent, StageStatus
from app.core.exceptions import AutoClipError, PipelineCancelledError
from app.core.logger import get_logger
from app.engine.project import ProcessingStatus, Project

logger = get_logger("engine.pipeline")

ProgressCallback = Callable[[PipelineProgressEvent], None]


@dataclass
class PipelineContext:
    """Shared mutable context passed across pipeline stages."""

    project: Project
    cancel_event: threading.Event = field(default_factory=threading.Event)
    data: dict[str, Any] = field(default_factory=dict)

    def check_cancelled(self) -> None:
        if self.cancel_event.is_set():
            raise PipelineCancelledError("Procesamiento cancelado por el usuario.")


class PipelineStage(ABC):
    """Contract for an individual processing stage."""

    stage_id: str = "base"
    stage_name: str = "Etapa base"
    is_placeholder: bool = False

    @abstractmethod
    def run(self, context: PipelineContext) -> None:
        """Execute this stage against the pipeline context."""


class ProcessingPipeline:
    """Executes an ordered sequence of PipelineStage instances."""

    def __init__(self, stages: list[PipelineStage]) -> None:
        self.stages = stages

    def execute(
        self,
        context: PipelineContext,
        on_progress: ProgressCallback | None = None,
    ) -> None:
        total = max(1, len(self.stages))
        context.project.status = ProcessingStatus.RUNNING
        context.project.last_error = None

        for index, stage in enumerate(self.stages):
            context.check_cancelled()
            base_progress = int((index / total) * 100)

            self._emit(
                on_progress,
                PipelineProgressEvent(
                    stage_id=stage.stage_id,
                    stage_name=stage.stage_name,
                    status=StageStatus.RUNNING,
                    overall_progress=base_progress,
                    message=f"Ejecutando {stage.stage_name}...",
                ),
            )

            try:
                stage.run(context)
            except PipelineCancelledError:
                context.project.status = ProcessingStatus.CANCELLED
                self._emit(
                    on_progress,
                    PipelineProgressEvent(
                        stage_id=stage.stage_id,
                        stage_name=stage.stage_name,
                        status=StageStatus.CANCELLED,
                        overall_progress=base_progress,
                        message="Procesamiento cancelado.",
                    ),
                )
                raise
            except AutoClipError as exc:
                context.project.status = ProcessingStatus.FAILED
                context.project.last_error = str(exc)
                self._emit(
                    on_progress,
                    PipelineProgressEvent(
                        stage_id=stage.stage_id,
                        stage_name=stage.stage_name,
                        status=StageStatus.FAILED,
                        overall_progress=base_progress,
                        message=str(exc),
                    ),
                )
                raise
            except Exception as exc:
                context.project.status = ProcessingStatus.FAILED
                context.project.last_error = str(exc)
                logger.exception("Error inesperado en etapa %s", stage.stage_id)
                self._emit(
                    on_progress,
                    PipelineProgressEvent(
                        stage_id=stage.stage_id,
                        stage_name=stage.stage_name,
                        status=StageStatus.FAILED,
                        overall_progress=base_progress,
                        message=f"Error inesperado: {exc}",
                    ),
                )
                raise

            done_progress = int(((index + 1) / total) * 100)
            status = StageStatus.SKIPPED if stage.is_placeholder else StageStatus.COMPLETED
            msg = (
                f"{stage.stage_name} (pendiente de implementación)"
                if stage.is_placeholder
                else f"{stage.stage_name} completada."
            )
            self._emit(
                on_progress,
                PipelineProgressEvent(
                    stage_id=stage.stage_id,
                    stage_name=stage.stage_name,
                    status=status,
                    overall_progress=done_progress,
                    message=msg,
                ),
            )

        context.project.status = ProcessingStatus.COMPLETED

    @staticmethod
    def _emit(
        callback: ProgressCallback | None,
        event: PipelineProgressEvent,
    ) -> None:
        if callback is not None:
            callback(event)
