"""Scan orchestration: inventory, sampling, scanners, report."""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from lethe import __version__
from lethe.core.errors import MediaDependencyError
from lethe.dataset import detect_dataset
from lethe.inventory import build_inventory, inventory_digest
from lethe.scan._deps import import_av, import_cv2
from lethe.scan.faces import FaceDetector, HaarFaceDetector
from lethe.scan.metadata import ContainerInfo, inspect_container
from lethe.scan.models import (
    ReportDataset,
    SamplingPolicy,
    ScannerResult,
    ScanReport,
    VideoResult,
    summarize,
)
from lethe.scan.sampling import sample_indices

VIDEO_EXTENSIONS = frozenset({".mp4", ".m4v", ".mov", ".mkv", ".webm", ".avi"})
Progress = Callable[[int, int, str], None]


def _scan_frames(
    cv2: Any, path: Path, policy: SamplingPolicy, detector: FaceDetector | None
) -> dict[str, Any]:
    capture = cv2.VideoCapture(str(path))
    try:
        if not capture.isOpened():
            return {"readable": False}
        fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
        count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        known_count = count if count > 0 else None
        known_fps = fps if fps > 0 else None
        wanted = sample_indices(known_count, known_fps, policy)
        wanted_set = set(wanted)
        last = wanted[-1]
        sampled: list[int] = []
        face_counts: list[int] = []
        index = 0
        while index <= last and capture.grab():
            if index in wanted_set:
                ok, frame = capture.retrieve()
                if ok:
                    sampled.append(index)
                    if detector is not None:
                        face_counts.append(detector.count_faces(frame))
            index += 1
        if not sampled:
            return {"readable": False}
        return {
            "readable": True,
            "width": width or None,
            "height": height or None,
            "fps": known_fps,
            "frame_count": known_count,
            "duration_seconds": (
                round(known_count / known_fps, 3) if known_count and known_fps else None
            ),
            "sampled_frame_indices": tuple(sampled),
            "face_counts": face_counts,
        }
    except cv2.error:
        return {"readable": False}
    finally:
        capture.release()


def run_scan(
    root: str | Path,
    *,
    policy: SamplingPolicy | None = None,
    faces: bool = True,
    metadata: bool = True,
    face_detector: FaceDetector | None = None,
    progress: Progress | None = None,
) -> ScanReport:
    policy = policy or SamplingPolicy()
    cv2 = import_cv2()  # video probing needs OpenCV; fail early with an install hint
    descriptor = detect_dataset(root)
    inventory = build_inventory(descriptor.root, hash_files=True)
    videos_entries = [e for e in inventory if Path(e.path).suffix.lower() in VIDEO_EXTENSIONS]

    face_result: ScannerResult
    detector: FaceDetector | None = None
    if not faces:
        face_result = ScannerResult(
            name="face-detection", version="-", status="not_run", detail="Disabled by user."
        )
    else:
        try:
            detector = face_detector or HaarFaceDetector()
            face_result = ScannerResult(
                name="face-detection",
                version=f"{detector.name}@{detector.version}",
                status="completed",
                parameters=dict(detector.parameters),
            )
        except MediaDependencyError as exc:
            face_result = ScannerResult(
                name="face-detection", version="-", status="unavailable", detail=str(exc)
            )

    meta_result: ScannerResult
    meta_enabled = False
    if not metadata:
        meta_result = ScannerResult(
            name="container-metadata", version="-", status="not_run", detail="Disabled by user."
        )
    else:
        try:
            meta_result = ScannerResult(
                name="container-metadata",
                version=f"pyav-{import_av().__version__}",
                status="completed",
            )
            meta_enabled = True
        except MediaDependencyError as exc:
            meta_result = ScannerResult(
                name="container-metadata", version="-", status="unavailable", detail=str(exc)
            )

    results: list[VideoResult] = []
    meta_failures = 0
    for number, entry in enumerate(videos_entries, start=1):
        if progress:
            progress(number, len(videos_entries), entry.path)
        path = descriptor.root / entry.path
        frames = _scan_frames(cv2, path, policy, detector)
        info: ContainerInfo | None = inspect_container(path) if meta_enabled else None
        if meta_enabled and info is None:
            meta_failures += 1

        readable = bool(frames["readable"])
        counts: list[int] = frames.get("face_counts", [])
        if face_result.status != "completed":
            outcome = "unavailable" if face_result.status == "unavailable" else "not_run"
        elif not readable:
            outcome = "unreadable"
        elif any(counts):
            outcome = "detections"
        else:
            outcome = "no_detection_in_sample"
        results.append(
            VideoResult(
                path=entry.path,
                readable=readable,
                width=frames.get("width"),
                height=frames.get("height"),
                fps=frames.get("fps"),
                frame_count=frames.get("frame_count"),
                duration_seconds=frames.get("duration_seconds"),
                sampled_frame_indices=frames.get("sampled_frame_indices", ()),
                has_audio=info.has_audio if info else None,
                metadata_keys=info.metadata_keys if info else (),
                sensitive_metadata_keys=info.sensitive_metadata_keys if info else (),
                face_outcome=outcome,
                frames_with_faces=sum(1 for c in counts if c > 0),
                total_face_detections=sum(counts),
                max_faces_in_frame=max(counts, default=0),
            )
        )

    unreadable = sum(1 for v in results if not v.readable)
    if face_result.status == "completed" and unreadable:
        face_result = face_result.model_copy(
            update={"status": "partial", "detail": f"{unreadable} video(s) could not be decoded."}
        )
    if meta_result.status == "completed" and meta_failures:
        meta_result = meta_result.model_copy(
            update={"status": "partial", "detail": f"{meta_failures} container(s) unreadable."}
        )

    scanners = (face_result, meta_result)
    videos = tuple(results)
    return ScanReport(
        report_id=str(uuid.uuid4()),
        created_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        lethe_version=__version__,
        dataset=ReportDataset(format=descriptor.format, format_version=descriptor.format_version),
        inventory_sha256=inventory_digest(inventory),
        file_count=len(inventory),
        sampling=policy,
        scanners=scanners,
        videos=videos,
        summary=summarize(videos, scanners),
    )
