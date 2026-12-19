"""Subtitle generation stage (SRT + styled ASS) synchronized to the edit plan."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.engine.editing.stages import remap_timestamp
from app.engine.pipeline import PipelineContext, PipelineStage


def _format_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def _format_ass_time(seconds: float) -> str:
    cs_total = max(0, int(round(seconds * 100)))
    hours, rem = divmod(cs_total, 360_000)
    minutes, rem = divmod(rem, 6_000)
    secs, cs = divmod(rem, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


def _chunk_words(
    words: list[dict[str, Any]],
    max_words: int = 5,
) -> list[list[dict[str, Any]]]:
    chunks: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for w in words:
        current.append(w)
        if len(current) >= max_words or w["word"].endswith((".", "!", "?", ",")):
            chunks.append(current)
            current = []
    if current:
        chunks.append(current)
    return chunks


class SubtitleGenerationStage(PipelineStage):
    stage_id = "subtitle_generation"
    stage_name = "Generación de subtítulos (SRT / ASS)"

    def __init__(self, max_words_per_line: int = 5) -> None:
        self.max_words_per_line = max_words_per_line

    def run(self, context: PipelineContext) -> None:
        context.log("Generando subtítulos sincronizados (SRT y ASS).")
        work_dir = Path(context.project.working_dir)
        srt_path = work_dir / "intermediate" / "subtitles.srt"
        ass_path = work_dir / "intermediate" / "subtitles.ass"

        transcription = context.data.get("transcription", {})
        keep_segments = context.data.get("edit_plan", {}).get("segments", [])
        metadata = context.project.metadata
        width = metadata.width if metadata and metadata.width > 0 else 1080
        height = metadata.height if metadata and metadata.height > 0 else 1920

        # Collect remapped words or fallback to segment-level text
        remapped_cues: list[dict[str, Any]] = []
        all_words: list[dict[str, Any]] = []
        for seg in transcription.get("segments", []):
            for w in seg.get("words", []):
                new_s = remap_timestamp(w["start"], keep_segments)
                new_e = remap_timestamp(w["end"], keep_segments)
                if new_s is not None and new_e is not None and new_e > new_s:
                    all_words.append({"start": new_s, "end": new_e, "word": w["word"]})

        if all_words:
            for chunk in _chunk_words(all_words, max_words=self.max_words_per_line):
                remapped_cues.append(
                    {
                        "start": chunk[0]["start"],
                        "end": chunk[-1]["end"],
                        "text": " ".join(w["word"] for w in chunk),
                        "words": chunk,
                    }
                )
        else:
            for seg in transcription.get("segments", []):
                new_s = remap_timestamp(seg["start"], keep_segments)
                new_e = remap_timestamp(seg["end"], keep_segments)
                if new_s is not None and new_e is not None and new_e > new_s:
                    remapped_cues.append(
                        {"start": new_s, "end": new_e, "text": seg["text"], "words": []}
                    )

        # Write SRT
        srt_lines: list[str] = []
        for idx, cue in enumerate(remapped_cues, start=1):
            srt_lines.append(
                f"{idx}\n"
                f"{_format_srt_time(cue['start'])} --> {_format_srt_time(cue['end'])}\n"
                f"{cue['text']}\n"
            )
        srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

        # Write ASS with bold white text, dark outline, and adaptable font size
        font_size = max(32, int(min(width, height) * 0.055))
        margin_v = max(40, int(height * 0.08))
        ass_header = (
            "[Script Info]\n"
            "ScriptType: v4.00+\n"
            f"PlayResX: {width}\n"
            f"PlayResY: {height}\n"
            "WrapStyle: 2\n\n"
            "[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
            "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
            "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
            "Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"Style: Default,Segoe UI,{font_size},&H00FFFFFF,&H0000D7FF,"
            "&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,40,40,"
            f"{margin_v},1\n\n"
            "[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        )

        ass_events: list[str] = []
        for cue in remapped_cues:
            start_str = _format_ass_time(cue["start"])
            end_str = _format_ass_time(cue["end"])
            if cue["words"]:
                karaoke_parts = []
                for w in cue["words"]:
                    dur_cs = max(1, int(round((w["end"] - w["start"]) * 100)))
                    karaoke_parts.append(f"{{\\kf{dur_cs}}}{w['word']}")
                text_line = " ".join(karaoke_parts)
            else:
                text_line = cue["text"]
            ass_events.append(
                f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{text_line}"
            )

        ass_path.write_text(ass_header + "\n".join(ass_events) + "\n", encoding="utf-8")
        context.data["srt_path"] = srt_path
        context.data["ass_path"] = ass_path
        context.project.artifacts["subtitles_srt"] = str(srt_path)
        context.project.artifacts["subtitles_ass"] = str(ass_path)
        context.log(f"Subtítulos generados ({len(remapped_cues)} bloques).")
