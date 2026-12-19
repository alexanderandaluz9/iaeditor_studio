"""Editing engine: builds a validated, non-destructive timeline edit plan."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.engine.pipeline import PipelineContext, PipelineStage


def build_edit_plan(
    speech_segments: list[dict[str, float]],
    total_duration: float,
    margin_before: float = 0.10,
    margin_after: float = 0.15,
    merge_gap: float = 0.35,
) -> list[dict[str, float]]:
    """Merge nearby speech intervals with safety margins to avoid cutting words."""
    if not speech_segments:
        return [{"start": 0.0, "end": round(max(0.1, total_duration), 3)}]

    padded: list[list[float]] = []
    for seg in speech_segments:
        s = max(0.0, float(seg["start"]) - margin_before)
        e = min(total_duration, float(seg["end"]) + margin_after)
        if e > s:
            padded.append([s, e])

    if not padded:
        return [{"start": 0.0, "end": round(max(0.1, total_duration), 3)}]

    padded.sort(key=lambda x: x[0])
    merged: list[list[float]] = [padded[0]]
    for s, e in padded[1:]:
        prev_s, prev_e = merged[-1]
        if s - prev_e <= merge_gap:
            merged[-1][1] = max(prev_e, e)
        else:
            merged.append([s, e])

    return [
        {"start": round(s, 3), "end": round(e, 3)}
        for s, e in merged
        if (e - s) >= 0.15
    ]


def remap_timestamp(t: float, keep_segments: list[dict[str, float]]) -> float | None:
    """Map an original timestamp `t` into the concatenated timeline, or None if cut."""
    offset = 0.0
    for seg in keep_segments:
        s, e = seg["start"], seg["end"]
        if s <= t <= e:
            return round(offset + (t - s), 3)
        offset += e - s
    return None


class TimelineGenerationStage(PipelineStage):
    stage_id = "timeline_generation"
    stage_name = "Generación de línea de tiempo"

    def run(self, context: PipelineContext) -> None:
        context.log("Construyendo plan de edición y línea de tiempo.")
        work_dir = Path(context.project.working_dir)
        plan_file = work_dir / "intermediate" / "edit_plan.json"

        metadata = context.project.metadata
        total_duration = metadata.duration_seconds if metadata else 0.0
        vad_data = context.data.get("vad_segments", {})
        speech_segments = vad_data.get("speech_segments", [])

        keep_segments = build_edit_plan(speech_segments, total_duration)
        kept_duration = round(sum(s["end"] - s["start"] for s in keep_segments), 3)

        plan: dict[str, Any] = {
            "source_duration": round(total_duration, 3),
            "edited_duration": kept_duration,
            "segments": keep_segments,
        }
        plan_file.write_text(
            json.dumps(plan, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        context.data["edit_plan"] = plan
        context.project.artifacts["edit_plan"] = str(plan_file)
        context.log(
            f"Línea de tiempo generada: {len(keep_segments)} fragmentos "
            f"({kept_duration:.1f}s de {total_duration:.1f}s)."
        )
