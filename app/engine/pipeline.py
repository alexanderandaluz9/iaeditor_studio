"""Modular processing pipeline with cooperative cancellation, real-time logs, and progress events."""

from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from app.core.events import PipelineLogEvent, PipelineProgressEvent, StageStatus
from app.core.exceptions import AutoClipError, PipelineCancelledError
from app.core.logger import get_logger
from app.engine.project import ProcessingStatus, Project

logger = get_logger("engine.pipeline")

ProgressCallback = Callable[[PipelineProgressEvent], None]
LogCallback = Callable[[PipelineLogEvent], None]


@dataclass
class PipelineContext:
    """Shared mutable context passed across pipeline stages."""

    project: Project
    cancel_event: threading.Event = field(default_factory=threading.Event)
    data: dict[str, Any] = field(default_factory=dict)
    _log_callback: LogCallback | None = field(default=None, repr=False)
    _stage_progress_callback: Callable[[int, str], None] | None = field(
        default=None, repr=False
    )

    def check_cancelled(self) -> None:
        if self.cancel_event.is_set():
            raise PipelineCancelledError("Procesamiento cancelado por el usuario.")

    def log(self, message: str, level: str = "INFO") -> None:
        """Emit a real-time log message to both the logger and UI callback."""
        logger.info("[%s] %s", self.project.project_id, message)
        if self._log_callback is not None:
            self._log_callback(PipelineLogEvent(message=message, level=level))

    def report_stage_progress(self, percent: int, message: str = "") -> None:
        """Report intra-stage progress (0..100) to update overall progress smoothly."""
        clamped = max(0, min(100, int(percent)))
        if self._stage_progress_callback is not None:
            self._stage_progress_callback(clamped, message)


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
        on_log: LogCallback | None = None,
    ) -> None:
        total = max(1, len(self.stages))
        context._log_callback = on_log
        context.project.status = ProcessingStatus.RUNNING
        context.project.last_error = None
        context.log("Proyecto iniciado.")

        for index, stage in enumerate(self.stages):
            context.check_cancelled()
            base_progress = int((index / total) * 100)
            next_progress = int(((index + 1) / total) * 100)
            stage_start = time.monotonic()

            def _on_sub_progress(
                pct: int,
                msg: str,
                _stage: PipelineStage = stage,
                _base: int = base_progress,
                _next: int = next_progress,
            ) -> None:
                overall = _base + int((pct / 100.0) * (_next - _base))
                self._emit(
                    on_progress,
                    PipelineProgressEvent(
                        stage_id=_stage.stage_id,
                        stage_name=_stage.stage_name,
                        status=StageStatus.RUNNING,
                        overall_progress=overall,
                        stage_progress=pct,
                        message=msg or f"Ejecutando {_stage.stage_name}...",
                    ),
                )

            context._stage_progress_callback = _on_sub_progress

            self._emit(
                on_progress,
                PipelineProgressEvent(
                    stage_id=stage.stage_id,
                    stage_name=stage.stage_name,
                    status=StageStatus.RUNNING,
                    overall_progress=base_progress,
                    stage_progress=0,
                    message=f"Ejecutando {stage.stage_name}...",
                ),
            )

            try:
                stage.run(context)
            except PipelineCancelledError:
                elapsed = time.monotonic() - stage_start
                context.project.status = ProcessingStatus.CANCELLED
                context.log(f"Procesamiento cancelado en {stage.stage_name}.", level="WARNING")
                self._emit(
                    on_progress,
                    PipelineProgressEvent(
                        stage_id=stage.stage_id,
                        stage_name=stage.stage_name,
                        status=StageStatus.CANCELLED,
                        overall_progress=base_progress,
                        duration_seconds=elapsed,
                        message="Procesamiento cancelado.",
                    ),
                )
                raise
            except AutoClipError as exc:
                elapsed = time.monotonic() - stage_start
                context.project.status = ProcessingStatus.FAILED
                context.project.last_error = str(exc)
                context.log(f"Error en {stage.stage_name}: {exc}", level="ERROR")
                self._emit(
                    on_progress,
                    PipelineProgressEvent(
                        stage_id=stage.stage_id,
                        stage_name=stage.stage_name,
                        status=StageStatus.FAILED,
                        overall_progress=base_progress,
                        duration_seconds=elapsed,
                        message=str(exc),
                    ),
                )
                raise
            except Exception as exc:
                elapsed = time.monotonic() - stage_start
                context.project.status = ProcessingStatus.FAILED
                context.project.last_error = str(exc)
                logger.exception("Error inesperado en etapa %s", stage.stage_id)
                context.log(f"Error inesperado en {stage.stage_name}: {exc}", level="ERROR")
                self._emit(
                    on_progress,
                    PipelineProgressEvent(
                        stage_id=stage.stage_id,
                        stage_name=stage.stage_name,
                        status=StageStatus.FAILED,
                        overall_progress=base_progress,
                        duration_seconds=elapsed,
                        message=f"Error inesperado: {exc}",
                    ),
                )
                raise
            finally:
                context._stage_progress_callback = None

            elapsed = time.monotonic() - stage_start
            status = StageStatus.SKIPPED if stage.is_placeholder else StageStatus.COMPLETED
            msg = (
                f"{stage.stage_name} (omitida)"
                if stage.is_placeholder
                else f"{stage.stage_name} completada."
            )
            self._emit(
                on_progress,
                PipelineProgressEvent(
                    stage_id=stage.stage_id,
                    stage_name=stage.stage_name,
                    status=status,
                    overall_progress=next_progress,
                    stage_progress=100,
                    duration_seconds=elapsed,
                    message=msg,
                ),
            )

        context.project.status = ProcessingStatus.COMPLETED
        context.log("Procesamiento completado exitosamente.")

    @staticmethod
    def _emit(
        callback: ProgressCallback | None,
        event: PipelineProgressEvent,
    ) -> None:
        if callback is not None:
            callback(event)
