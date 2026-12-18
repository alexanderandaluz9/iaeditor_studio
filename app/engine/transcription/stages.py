"""Placeholder contracts for future audio extraction, transcription, and silence detection."""

from __future__ import annotations

from app.engine.pipeline import PipelineContext, PipelineStage


class AudioExtractionStage(PipelineStage):
    stage_id = "audio_extraction"
    stage_name = "Extracción de audio"
    is_placeholder = True

    def run(self, context: PipelineContext) -> None:
        context.check_cancelled()


class TranscriptionStage(PipelineStage):
    stage_id = "transcription"
    stage_name = "Transcripción automática (Faster-Whisper)"
    is_placeholder = True

    def run(self, context: PipelineContext) -> None:
        context.check_cancelled()


class SilenceDetectionStage(PipelineStage):
    stage_id = "silence_detection"
    stage_name = "Detección de silencios (Silero VAD)"
    is_placeholder = True

    def run(self, context: PipelineContext) -> None:
        context.check_cancelled()
