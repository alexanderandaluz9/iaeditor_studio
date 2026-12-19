"""Audio extraction, Faster-Whisper transcription, and Silero VAD silence detection."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.exceptions import MediaProcessingError
from app.engine.pipeline import PipelineContext, PipelineStage
from app.infrastructure.ffmpeg.ffmpeg_runner import extract_audio_wav


def _select_whisper_device() -> tuple[str, str]:
    """Select CUDA/float16 when available, otherwise CPU/int8."""
    try:
        import torch

        if torch.cuda.is_available():
            return "cuda", "float16"
    except Exception:
        pass
    return "cpu", "int8"


class AudioExtractionStage(PipelineStage):
    stage_id = "audio_extraction"
    stage_name = "Extracción de audio"

    def run(self, context: PipelineContext) -> None:
        work_dir = Path(context.project.working_dir)
        audio_path = work_dir / "audio" / "audio_16k.wav"
        if audio_path.exists() and audio_path.stat().st_size > 0:
            context.log("Audio ya extraído previamente; reutilizando archivo.")
            context.data["audio_path"] = audio_path
            context.project.artifacts["audio_wav"] = str(audio_path)
            return

        context.log("Extrayendo pista de audio (16 kHz mono WAV).")
        metadata = context.project.metadata
        duration = metadata.duration_seconds if metadata else None

        extract_audio_wav(
            input_video=Path(context.project.source_video),
            output_wav=audio_path,
            total_duration_seconds=duration,
            cancel_event=context.cancel_event,
            on_progress=lambda pct: context.report_stage_progress(
                pct, f"Extrayendo audio ({pct}%)..."
            ),
        )
        context.data["audio_path"] = audio_path
        context.project.artifacts["audio_wav"] = str(audio_path)
        context.log("Extracción de audio completada.")


class TranscriptionStage(PipelineStage):
    stage_id = "transcription"
    stage_name = "Transcripción automática (Faster-Whisper)"

    def __init__(self, model_size: str = "small", language: str | None = None) -> None:
        self.model_size = model_size
        self.language = language

    def run(self, context: PipelineContext) -> None:
        work_dir = Path(context.project.working_dir)
        transcript_file = work_dir / "intermediate" / "transcription.json"

        if transcript_file.exists():
            try:
                cached = json.loads(transcript_file.read_text(encoding="utf-8"))
                if "segments" in cached:
                    context.log("Transcripción encontrada en caché; reutilizando.")
                    context.data["transcription"] = cached
                    context.project.artifacts["transcription"] = str(transcript_file)
                    return
            except Exception:
                pass

        audio_path = Path(context.data["audio_path"])
        device, compute_type = _select_whisper_device()
        context.log(
            f"Cargando modelo Faster-Whisper '{self.model_size}' ({device}/{compute_type})."
        )
        context.report_stage_progress(10, "Cargando modelo Faster-Whisper...")

        try:
            from faster_whisper import WhisperModel

            model = WhisperModel(
                self.model_size,
                device=device,
                compute_type=compute_type,
            )
        except Exception as exc:
            raise MediaProcessingError(
                f"No se pudo cargar/descargar Faster-Whisper ({self.model_size}): {exc}"
            ) from exc

        context.check_cancelled()
        context.log("Transcripción iniciada.")
        context.report_stage_progress(25, "Transcribiendo audio...")

        try:
            import wave
            import numpy as np

            with wave.open(str(audio_path), "rb") as wf:
                frames = wf.readframes(wf.getnframes())
                audio_np = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0

            segments_iter, info = model.transcribe(
                audio_np,
                language=self.language,
                word_timestamps=True,
                vad_filter=False,
            )
            total_dur = getattr(info, "duration", 0.0) or 1.0
            segments_out: list[dict[str, Any]] = []

            for seg in segments_iter:
                context.check_cancelled()
                words_out = [
                    {
                        "start": round(float(w.start), 3),
                        "end": round(float(w.end), 3),
                        "word": w.word.strip(),
                    }
                    for w in (seg.words or [])
                    if w.word and w.word.strip()
                ]
                segments_out.append(
                    {
                        "start": round(float(seg.start), 3),
                        "end": round(float(seg.end), 3),
                        "text": seg.text.strip(),
                        "words": words_out,
                    }
                )
                pct = 25 + int(min(1.0, seg.end / total_dur) * 70)
                context.report_stage_progress(pct, f"Transcribiendo ({pct}%)...")

            result: dict[str, Any] = {
                "language": getattr(info, "language", self.language or "auto"),
                "duration": round(float(total_dur), 3),
                "segments": segments_out,
            }
        except Exception as exc:
            if "cancel" in type(exc).__name__.lower():
                raise
            raise MediaProcessingError(f"Error durante la transcripción: {exc}") from exc

        transcript_file.write_text(
            json.dumps(result, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        context.data["transcription"] = result
        context.project.artifacts["transcription"] = str(transcript_file)
        context.log(
            f"Transcripción completada ({len(segments_out)} segmentos, idioma: {result['language']})."
        )


class SilenceDetectionStage(PipelineStage):
    stage_id = "silence_detection"
    stage_name = "Detección de silencios (Silero VAD)"

    def __init__(
        self,
        min_silence_duration_ms: int = 450,
        speech_pad_ms: int = 150,
        min_speech_duration_ms: int = 250,
    ) -> None:
        self.min_silence_duration_ms = min_silence_duration_ms
        self.speech_pad_ms = speech_pad_ms
        self.min_speech_duration_ms = min_speech_duration_ms

    def run(self, context: PipelineContext) -> None:
        work_dir = Path(context.project.working_dir)
        vad_file = work_dir / "intermediate" / "vad_segments.json"
        audio_path = Path(context.data["audio_path"])

        context.log("Analizando intervalos de voz y silencios con Silero VAD.")
        context.report_stage_progress(20, "Cargando Silero VAD...")

        try:
            import wave
            import numpy as np
            import torch
            from silero_vad import get_speech_timestamps, load_silero_vad

            model = load_silero_vad(onnx=True)
            with wave.open(str(audio_path), "rb") as wf:
                frames = wf.readframes(wf.getnframes())
                wav = torch.from_numpy(
                    np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
                )
            context.check_cancelled()
            context.report_stage_progress(55, "Detectando actividad de voz...")

            speech_timestamps = get_speech_timestamps(
                wav,
                model,
                sampling_rate=16000,
                min_silence_duration_ms=self.min_silence_duration_ms,
                speech_pad_ms=self.speech_pad_ms,
                min_speech_duration_ms=self.min_speech_duration_ms,
                return_seconds=True,
            )
        except Exception as exc:
            if "cancel" in type(exc).__name__.lower():
                raise
            raise MediaProcessingError(f"Error en Silero VAD: {exc}") from exc

        vad_data = {
            "min_silence_duration_ms": self.min_silence_duration_ms,
            "speech_pad_ms": self.speech_pad_ms,
            "speech_segments": [
                {"start": round(float(s["start"]), 3), "end": round(float(s["end"]), 3)}
                for s in speech_timestamps
            ],
        }
        vad_file.write_text(
            json.dumps(vad_data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        context.data["vad_segments"] = vad_data
        context.project.artifacts["vad_segments"] = str(vad_file)
        context.log(
            f"Detección de silencios completada ({len(vad_data['speech_segments'])} intervalos de voz)."
        )
