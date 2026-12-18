"""Media validation, metadata extraction, and test processing stages."""

from __future__ import annotations

from pathlib import Path

from app.core.config import SUPPORTED_VIDEO_EXTENSIONS
from app.core.exceptions import ValidationError
from app.engine.pipeline import PipelineContext, PipelineStage
from app.infrastructure.ffmpeg.ffmpeg_runner import generate_test_clip
from app.infrastructure.ffmpeg.ffprobe import probe_video


class MediaValidationStage(PipelineStage):
    stage_id = "media_validation"
    stage_name = "Validación de archivo multimedia"

    def run(self, context: PipelineContext) -> None:
        source = Path(context.project.source_video)
        if not source.exists() or not source.is_file():
            raise ValidationError(f"El archivo de video no existe: {source}")
        if source.suffix.lower() not in SUPPORTED_VIDEO_EXTENSIONS:
            raise ValidationError(
                f"Formato no compatible ({source.suffix}). "
                f"Formatos soportados: {', '.join(SUPPORTED_VIDEO_EXTENSIONS)}"
            )


class MetadataExtractionStage(PipelineStage):
    stage_id = "metadata_extraction"
    stage_name = "Análisis de metadatos (FFprobe)"

    def run(self, context: PipelineContext) -> None:
        source = Path(context.project.source_video)
        metadata = probe_video(source)
        context.project.metadata = metadata
        context.data["metadata"] = metadata


class TestProcessingStage(PipelineStage):
    stage_id = "test_processing"
    stage_name = "Procesamiento de prueba (FFmpeg)"

    def run(self, context: PipelineContext) -> None:
        source = Path(context.project.source_video)
        work_dir = Path(context.project.working_dir)
        output_clip = work_dir / "intermediate" / "test_preview.mp4"
        generate_test_clip(
            input_video=source,
            output_video=output_clip,
            duration_seconds=3,
            cancel_event=context.cancel_event,
        )
        context.project.artifacts["test_preview"] = str(output_clip)
