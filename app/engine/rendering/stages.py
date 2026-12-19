"""Real FFmpeg rendering and MP4 export stage with NVENC/CPU fallback."""

from __future__ import annotations

from pathlib import Path

from app.engine.pipeline import PipelineContext, PipelineStage
from app.infrastructure.ffmpeg.ffmpeg_runner import run_ffmpeg_command
from app.infrastructure.gpu.detector import detect_system_capabilities


def _escape_ffmpeg_filter_path(path: Path) -> str:
    """Escape a Windows/POSIX path for FFmpeg's ass= filter."""
    posix = path.resolve().as_posix()
    return posix.replace(":", "\\:").replace("'", "\\'")


class RenderAndExportStage(PipelineStage):
    stage_id = "render_export"
    stage_name = "Renderizado y exportación MP4"

    def run(self, context: PipelineContext) -> None:
        work_dir = Path(context.project.working_dir)
        source_video = Path(context.project.source_video)
        plan = context.data["edit_plan"]
        segments = plan["segments"]
        edited_duration = float(plan["edited_duration"])
        ass_path: Path | None = context.data.get("ass_path")

        safe_stem = "".join(
            ch if ch.isalnum() or ch in ("-", "_") else "_"
            for ch in context.project.name
        ).strip("_") or "output"
        output_mp4 = work_dir / "exports" / f"{safe_stem}_edited.mp4"
        output_mp4.parent.mkdir(parents=True, exist_ok=True)

        # Build filter_complex script file to avoid Windows CLI length limits
        filter_lines: list[str] = []
        concat_inputs: list[str] = []
        for idx, seg in enumerate(segments):
            s = seg["start"]
            e = seg["end"]
            filter_lines.append(
                f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS[v{idx}];"
            )
            filter_lines.append(
                f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS[a{idx}];"
            )
            concat_inputs.append(f"[v{idx}][a{idx}]")

        n = len(segments)
        if ass_path and ass_path.exists():
            escaped_ass = _escape_ffmpeg_filter_path(ass_path)
            filter_lines.append(
                f"{''.join(concat_inputs)}concat=n={n}:v=1:a=1[vcat][aout];"
            )
            filter_lines.append(f"[vcat]ass='{escaped_ass}'[vout]")
        else:
            filter_lines.append(
                f"{''.join(concat_inputs)}concat=n={n}:v=1:a=1[vout][aout]"
            )

        filter_complex_str = "".join(filter_lines)
        filter_script = work_dir / "intermediate" / "filter_complex.txt"
        filter_script.write_text("\n".join(filter_lines), encoding="utf-8")

        caps = detect_system_capabilities()
        if caps.nvenc_available:
            vcodec_args = ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "23"]
            context.log("Renderizando MP4 con aceleración NVIDIA NVENC (h264_nvenc).")
        else:
            vcodec_args = ["-c:v", "libx264", "-preset", "medium", "-crf", "20"]
            context.log("Renderizando MP4 por CPU (libx264).")

        args = [
            "-i",
            str(source_video),
            "-filter_complex",
            filter_complex_str,
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            *vcodec_args,
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(output_mp4),
        ]

        run_ffmpeg_command(
            args,
            cancel_event=context.cancel_event,
            timeout_seconds=1800,
            total_duration_seconds=edited_duration,
            on_progress=lambda pct: context.report_stage_progress(
                pct, f"Renderizando MP4 ({pct}%)..."
            ),
        )

        context.project.artifacts["output_mp4"] = str(output_mp4)
        context.log(f"Exportación completada: {output_mp4}")
