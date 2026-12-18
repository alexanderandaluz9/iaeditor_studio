"""Centralized exception hierarchy for AutoClip Studio."""


class AutoClipError(Exception):
    """Base exception for all application-specific errors."""


class ValidationError(AutoClipError):
    """Raised when input files, project data, or configurations are invalid."""


class MediaProcessingError(AutoClipError):
    """Raised when FFmpeg, FFprobe, or media analysis fails."""


class ProjectStorageError(AutoClipError):
    """Raised when reading, writing, or managing project files fails."""


class PipelineCancelledError(AutoClipError):
    """Raised when a processing pipeline is cancelled by the user."""
