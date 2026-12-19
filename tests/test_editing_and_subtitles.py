"""Tests for edit plan generation, timestamp remapping, and subtitle generation."""

from pathlib import Path

from app.engine.editing.stages import build_edit_plan, remap_timestamp
from app.engine.editing.subtitles import SubtitleGenerationStage
from app.engine.pipeline import PipelineContext
from app.engine.project import EditingConfig, Project


def test_build_edit_plan_merges_close_segments_with_margins() -> None:
    speech = [
        {"start": 1.0, "end": 2.0},
        {"start": 2.2, "end": 3.0},
        {"start": 6.0, "end": 7.5},
    ]
    plan = build_edit_plan(speech, total_duration=10.0)
    assert len(plan) == 2
    assert plan[0]["start"] == 0.9
    assert plan[0]["end"] == 3.15
    assert plan[1]["start"] == 5.9
    assert plan[1]["end"] == 7.65


def test_remap_timestamp_maps_kept_and_excludes_cut() -> None:
    keep = [{"start": 1.0, "end": 3.0}, {"start": 5.0, "end": 7.0}]
    assert remap_timestamp(2.0, keep) == 1.0
    assert remap_timestamp(4.0, keep) is None
    assert remap_timestamp(6.0, keep) == 3.0


def test_subtitle_generation_creates_srt_and_ass(tmp_path: Path) -> None:
    video = tmp_path / "v.mp4"
    video.write_bytes(b"00")
    project = Project.create_new(
        projects_root=tmp_path / "projects",
        source_video=video,
        editing_config=EditingConfig("SubTest", "", "vertical_9_16", "dynamic"),
    )
    Path(project.working_dir, "intermediate").mkdir(parents=True, exist_ok=True)
    ctx = PipelineContext(project=project)
    ctx.data["edit_plan"] = {"segments": [{"start": 0.0, "end": 4.0}]}
    ctx.data["transcription"] = {
        "language": "es",
        "segments": [
            {
                "start": 0.5,
                "end": 2.0,
                "text": "Hola mundo",
                "words": [
                    {"start": 0.5, "end": 1.0, "word": "Hola"},
                    {"start": 1.1, "end": 2.0, "word": "mundo"},
                ],
            }
        ],
    }

    SubtitleGenerationStage().run(ctx)
    assert Path(project.artifacts["subtitles_srt"]).exists()
    assert Path(project.artifacts["subtitles_ass"]).exists()
