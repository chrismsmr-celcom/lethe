"""Versioned scan report contract.

The report stores counts and key names only. It never stores frames, face crops,
metadata values, or transcripts, so the report itself is not a privacy leak.
"""

from typing import Literal

from pydantic import Field

from lethe.core.strict import StrictModel

Sha256 = Field(pattern=r"^[a-f0-9]{64}$")

ScannerStatus = Literal["completed", "partial", "unavailable", "failed", "not_run"]
FaceOutcome = Literal["detections", "no_detection_in_sample", "unavailable", "unreadable", "not_run"]
Overall = Literal["findings_detected", "incomplete", "no_detections_in_sample", "no_media_found"]

DEFAULT_LIMITATIONS: tuple[str, ...] = (
    (
        "Face detection runs on sampled frames only; no detection in the sample does not prove "
        "that a video contains no faces."
    ),
    (
        "The default detector (OpenCV Haar cascade) targets frontal faces and has limited "
        "recall on profile, small, occluded, masked or motion-blurred faces."
    ),
    "Audio is detected as a stream only; speech content is not analysed.",
    "Metadata inspection lists tag key names only; tag values are not stored in this report.",
    "No OCR, license-plate, screen-text or object-level privacy scanning is performed.",
    "This report is evidence of what was inspected, not a privacy or legal certification.",
)


class SamplingPolicy(StrictModel):
    strategy: Literal["uniform"] = "uniform"
    interval_seconds: float = Field(default=2.0, gt=0)
    min_frames_per_video: int = Field(default=3, ge=1)
    max_frames_per_video: int = Field(default=30, ge=1)


class ScannerResult(StrictModel):
    name: str
    version: str
    status: ScannerStatus
    detail: str | None = None
    parameters: dict[str, str | int | float] = Field(default_factory=dict)


class VideoResult(StrictModel):
    path: str
    readable: bool
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    frame_count: int | None = None
    duration_seconds: float | None = None
    sampled_frame_indices: tuple[int, ...] = ()
    has_audio: bool | None = None
    metadata_keys: tuple[str, ...] = ()
    sensitive_metadata_keys: tuple[str, ...] = ()
    face_outcome: FaceOutcome = "not_run"
    frames_with_faces: int = Field(default=0, ge=0)
    total_face_detections: int = Field(default=0, ge=0)
    max_faces_in_frame: int = Field(default=0, ge=0)


class ScanSummary(StrictModel):
    overall: Overall
    complete: bool
    videos_total: int = Field(ge=0)
    videos_readable: int = Field(ge=0)
    videos_with_face_detections: int = Field(ge=0)
    videos_with_audio: int = Field(ge=0)
    videos_with_sensitive_metadata: int = Field(ge=0)
    sampled_frame_coverage: float | None = Field(default=None, ge=0, le=1)


class ReportDataset(StrictModel):
    format: str
    format_version: str


class ScanReport(StrictModel):
    schema_version: Literal["0.1.0"] = "0.1.0"
    report_id: str
    created_at: str
    lethe_version: str
    dataset: ReportDataset
    inventory_sha256: str = Sha256
    file_count: int = Field(ge=0)
    sampling: SamplingPolicy
    scanners: tuple[ScannerResult, ...]
    videos: tuple[VideoResult, ...]
    summary: ScanSummary
    limitations: tuple[str, ...] = DEFAULT_LIMITATIONS


def summarize(
    videos: tuple[VideoResult, ...], scanners: tuple[ScannerResult, ...]
) -> ScanSummary:
    readable = [v for v in videos if v.readable]
    with_faces = sum(1 for v in videos if v.face_outcome == "detections")
    with_audio = sum(1 for v in videos if v.has_audio)
    with_meta = sum(1 for v in videos if v.sensitive_metadata_keys)
    complete = all(s.status == "completed" for s in scanners) and len(readable) == len(videos)

    sampled = sum(len(v.sampled_frame_indices) for v in readable if v.frame_count)
    total = sum(v.frame_count for v in readable if v.frame_count)
    coverage = round(min(1.0, sampled / total), 6) if total else None

    if not videos:
        overall: Overall = "no_media_found"
    elif with_faces or with_audio or with_meta:
        overall = "findings_detected"
    elif not complete:
        overall = "incomplete"
    else:
        overall = "no_detections_in_sample"
    return ScanSummary(
        overall=overall,
        complete=complete,
        videos_total=len(videos),
        videos_readable=len(readable),
        videos_with_face_detections=with_faces,
        videos_with_audio=with_audio,
        videos_with_sensitive_metadata=with_meta,
        sampled_frame_coverage=coverage,
    )
