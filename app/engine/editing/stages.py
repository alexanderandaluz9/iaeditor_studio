"""Placeholder contracts for future scene analysis, editorial decisions, and timeline generation."""

from __future__ import annotations

from app.engine.pipeline import PipelineContext, PipelineStage


class SceneAnalysisStage(PipelineStage):
    stage_id = "scene_analysis"
    stage_name = "Análisis visual y de escenas (OpenCV / MediaPipe)"
    is_placeholder = True

    def run(self, context: PipelineContext) -> None:
        context.check_cancelled()


class EditorialDecisionsStage(PipelineStage):
    stage_id = "editorial_decisions"
    stage_name = "Decisiones editoriales"
    is_placeholder = True

    def run(self, context: PipelineContext) -> None:
        context.check_cancelled()


class TimelineGenerationStage(PipelineStage):
    stage_id = "timeline_generation"
    stage_name = "Generación de línea de tiempo"
    is_placeholder = True

    def run(self, context: PipelineContext) -> None:
        context.check_cancelled()
