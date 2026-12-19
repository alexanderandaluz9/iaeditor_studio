"""Media validation and metadata extraction stages."""

from __future__ import annotations

from pathlib import Path

from app.core.config import SUPPORTED_VIDEO_EXTENSIONS
from app.core.exceptions import ValidationError
from app.engine.pipeline import PipelineContext, PipelineStage
from app.infrastructure.ffmpeg.ffprobe import probe_video


class MediaValidationStage(PipelineStage):
    stage_id = "media_validation"
    stage_name = "Validación de archivo multimedia"

    def run(self, context: PipelineContext) -> None:
        context.log("Validando archivo multimedia.")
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
        context.log("Analizando metadatos del video con FFprobe.")
        source = Path(context.project.source_video)
        metadata = probe_video(source)
        context.project.metadata = metadata
        context.data["metadata"] = metadata
        if not metadata.has_audio:
            raise ValidationError(
                "El video no contiene pista de audio; se requiere audio para transcribir y detectar silencios."
            )
        context.log(
            f"Video: {metadata.resolution_label}, {metadata.duration_label}, {metadata.fps} fps."
        )
