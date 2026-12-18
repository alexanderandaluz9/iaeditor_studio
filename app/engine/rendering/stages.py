"""Placeholder contracts for future rendering and export stages."""

from __future__ import annotations

from app.engine.pipeline import PipelineContext, PipelineStage


class RenderingStage(PipelineStage):
    stage_id = "rendering"
    stage_name = "Renderizado"
    is_placeholder = True

    def run(self, context: PipelineContext) -> None:
        context.check_cancelled()


class ExportStage(PipelineStage):
    stage_id = "export"
    stage_name = "Exportación final"
    is_placeholder = True

    def run(self, context: PipelineContext) -> None:
        context.check_cancelled()
