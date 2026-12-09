"""Versioned scan report contract.

Reports contain opaque, report-scoped file identifiers rather than raw paths.
They store counts and metadata key names only, never media payloads or tag values.
"""

from typing import Literal

from pydantic import Field, model_validator

from lethe.core.strict import StrictModel

Sha256 = Field(pattern=r"^[a-f0-9]{64}$")

ScannerStatus = Literal["completed", "partial", "unavailable", "failed", "not_run"]
FaceOutcome = Literal["detections", "no_detection_in_sample", "unavailable", "unreadable", "failed", "not_run"]
Overall = Literal["findings_detected", "incomplete", "no_detections_in_sample", "no_media_found"]

DEFAULT_LIMITATIONS: tuple[str, ...] = (
    (
        "Face detection runs on sampled frames only; no detection in the sample does not prove "
        "that a video contains no faces."
    ),
    (
        "Face detection can miss small, profile, occluded, masked or motion-blurred faces; "
        "recall depends on the selected model and sampling policy."
    ),
    "Audio is detected as a stream only; speech content is not analysed.",
    "Metadata inspection lists tag key names only; tag values are not stored in this report.",
    "File identifiers are salted hashes of relative paths; they are not reversible by this report.",
    "Parquet scanning checks schema labels and selected string patterns only; it does not infer identity from numeric trajectories.",
    "Motion and robot-control columns are flagged for review, not classified as personal data by themselves.",
    "Parquet values are streamed in bounded batches; reports contain aggregate counts and column names, never cell values.",
    "Parquet scanning checks schema labels and selected string patterns only; it does not infer identity from numeric trajectories.",
    "Motion and robot-control columns are flagged for review, not classified as personal data by themselves.",
    "Parquet values are streamed in bounded batches; reports contain aggregate counts and column names, never cell values.",
    "No OCR, license-plate, screen-text or object-level privacy scanning is performed.",
    "This report is evidence of what was inspected, not a privacy or legal certification.",
)


class SamplingPolicy(StrictModel):
    strategy: Literal["uniform"] = "uniform"
    interval_seconds: float = Field(default=2.0, gt=0)
    min_frames_per_video: int = Field(default=3, ge=1)
    max_frames_per_video: int = Field(default=30, ge=1)

    @model_validator(mode="after")
    def validate_frame_bounds(self) -> "SamplingPolicy":
        if self.min_frames_per_video > self.max_frames_per_video:
            raise ValueError("min_frames_per_video cannot exceed max_frames_per_video")
        return self


class ScannerResult(StrictModel):
    name: str
    version: str
    status: ScannerStatus
    detail: str | None = None
    parameters: dict[str, str | int | float] = Field(default_factory=dict)


class VideoResult(StrictModel):
    path_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    readable: bool
    sampling_complete: bool = False
    planned_sample_count: int = Field(default=0, ge=0)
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


class TabularFileResult(StrictModel):
    path_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    readable: bool
    rows_total: int | None = Field(default=None, ge=0)
    rows_examined: int = Field(default=0, ge=0)
    scan_complete: bool
    columns_inspected: int = Field(default=0, ge=0)
    findings: tuple["TabularFinding", ...] = ()


class TabularFinding(StrictModel):
    column: str
    category: str
    severity: str
    schema_match: bool = False
    value_matches: int = Field(default=0, ge=0)
    note: str


class ScanReport(StrictModel):
    schema_version: Literal["0.3.0"] = "0.3.0"
    report_id: str
    created_at: str
    lethe_version: str
    dataset: ReportDataset
    inventory_sha256: str = Sha256
    path_salt: str = Field(pattern=r"^[a-f0-9]{32}$")
    dataset_stable: bool = True
    file_count: int = Field(ge=0)
    sampling: SamplingPolicy
    scanners: tuple[ScannerResult, ...]
    videos: tuple[VideoResult, ...]
    tabular_files: tuple[TabularFileResult, ...] = ()
    summary: ScanSummary
    limitations: tuple[str, ...] = DEFAULT_LIMITATIONS


def summarize(
    videos: tuple[VideoResult, ...], scanners: tuple[ScannerResult, ...]
) -> ScanSummary:
    readable = [v for v in videos if v.readable]
    with_faces = sum(1 for v in videos if v.face_outcome == "detections")
    with_audio = sum(1 for v in videos if v.has_audio)
    with_meta = sum(1 for v in videos if v.sensitive_metadata_keys)
    complete = (
        bool(videos)
        and all(s.status == "completed" for s in scanners)
        and len(readable) == len(videos)
        and all(v.sampling_complete for v in videos)
    )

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
