"""Scan orchestration: inventory, sampling, scanners, report."""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from lethe import __version__
from lethe.core.errors import LetheError, MediaDependencyError
from lethe.dataset import detect_dataset
from lethe.inventory import build_inventory, inventory_digest
from lethe.inventory.digest import path_identifier
from lethe.scan._deps import import_av, import_cv2
from lethe.scan.faces import FaceDetector, create_face_detector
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
from lethe.scan.tabular import scan_parquet_files

VIDEO_EXTENSIONS = frozenset({".mp4", ".m4v", ".mov", ".mkv", ".webm", ".avi"})
Progress = Callable[[int, int, str], None]


def _scan_frames(
    cv2: Any, path: Path, policy: SamplingPolicy, detector: FaceDetector | None
) -> dict[str, Any]:
    """Decode every planned sample and report incomplete reads explicitly."""
    capture = cv2.VideoCapture(str(path))
    try:
        if not capture.isOpened():
            return {"readable": False, "sampling_complete": False, "planned_sample_count": 0}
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
        active_detector = detector
        face_error: str | None = None
        index = 0
        while index <= last:
            if not capture.grab():
                break
            if index in wanted_set:
                ok, frame = capture.retrieve()
                if ok:
                    sampled.append(index)
                    if active_detector is not None:
                        try:
                            face_counts.append(active_detector.count_faces(frame))
                        except Exception as exc:  # noqa: BLE001 - isolate third-party face detector failures
                            face_error = type(exc).__name__
                            active_detector = None
            index += 1

        readable = bool(sampled)
        sampling_complete = readable and len(sampled) == len(wanted)
        if not readable:
            return {
                "readable": False,
                "sampling_complete": False,
                "planned_sample_count": len(wanted),
            }
        return {
            "readable": True,
            "sampling_complete": sampling_complete,
            "planned_sample_count": len(wanted),
            "width": width or None,
            "height": height or None,
            "fps": known_fps,
            "frame_count": known_count,
            "duration_seconds": (
                round(known_count / known_fps, 3) if known_count and known_fps else None
            ),
            "sampled_frame_indices": tuple(sampled),
            "face_counts": face_counts,
            "face_error": face_error,
        }
    except cv2.error:
        return {"readable": False, "sampling_complete": False, "planned_sample_count": 0}
    finally:
        capture.release()


def run_scan(
    root: str | Path,
    *,
    policy: SamplingPolicy | None = None,
    faces: bool = True,
    metadata: bool = True,
    face_detector: FaceDetector | None = None,
    face_model: Literal["auto", "haar", "yunet"] = "auto",
    face_model_path: Path | None = None,
    progress: Progress | None = None,
    tabular: bool = True,
) -> ScanReport:
    policy = policy or SamplingPolicy()
    cv2 = import_cv2()
    descriptor = detect_dataset(root)
    inventory = build_inventory(descriptor.root, hash_files=True)
    videos_entries = [e for e in inventory if Path(e.path).suffix.lower() in VIDEO_EXTENSIONS]
    path_salt = uuid.uuid4().hex
    tabular_result: ScannerResult | None = None
    tabular_files = ()
    if descriptor.format == "lerobot":
        if tabular:
            tabular_result, tabular_files = scan_parquet_files(
                descriptor.root, inventory, path_salt=path_salt
            )
        else:
            tabular_result = ScannerResult(
                name="parquet-tabular", version="-", status="not_run",
                detail="Disabled by user.",
            )

    if not faces:
        face_result = ScannerResult(
            name="face-detection", version="-", status="not_run", detail="Disabled by user."
        )
        detector = None
    else:
        try:
            detector = face_detector or create_face_detector(face_model, face_model_path)
            face_result = ScannerResult(
                name="face-detection",
                version=f"{detector.name}@{detector.version}",
                status="completed",
                parameters=dict(detector.parameters),
            )
        except MediaDependencyError as exc:
            detector = None
            face_result = ScannerResult(
                name="face-detection", version="-", status="unavailable", detail=str(exc)
            )

    if not metadata:
        meta_result = ScannerResult(
            name="container-metadata", version="-", status="not_run", detail="Disabled by user."
        )
        meta_enabled = False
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
            meta_enabled = False

    results: list[VideoResult] = []
    meta_failures = 0
    meta_unexpected_failures = 0
    incomplete_decodes = 0
    for number, entry in enumerate(videos_entries, start=1):
        if progress:
            progress(number, len(videos_entries), entry.path)
        path = descriptor.root / entry.path
        frames = _scan_frames(cv2, path, policy, detector)
        info: ContainerInfo | None = None
        if meta_enabled:
            try:
                info = inspect_container(path)
            except Exception as exc:  # noqa: BLE001 - isolate media parser failures
                meta_unexpected_failures += 1
                meta_error_type = type(exc).__name__
            else:
                if info is None:
                    meta_failures += 1

        if frames.get("face_error") and face_result.status == "completed":
            face_result = face_result.model_copy(
                update={
                    "status": "failed",
                    "detail": f"Face detector raised {frames['face_error']}; remaining face checks were stopped.",
                }
            )
            detector = None

        readable = bool(frames["readable"])
        sampling_complete = bool(frames.get("sampling_complete", False))
        if not readable or not sampling_complete:
            incomplete_decodes += 1
        counts: list[int] = frames.get("face_counts", [])
        if face_result.status != "completed":
            if face_result.status == "unavailable":
                outcome = "unavailable"
            elif face_result.status == "failed":
                outcome = "failed"
            else:
                outcome = "not_run"
        elif not readable:
            outcome = "unreadable"
        elif any(counts):
            outcome = "detections"
        else:
            outcome = "no_detection_in_sample"
        results.append(
            VideoResult(
                path_id=path_identifier(entry.path, path_salt),
                readable=readable,
                sampling_complete=sampling_complete,
                planned_sample_count=frames.get("planned_sample_count", 0),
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

    if face_result.status == "completed" and incomplete_decodes:
        face_result = face_result.model_copy(
            update={
                "status": "partial",
                "detail": (
                    f"{incomplete_decodes} video(s) were unreadable or did not yield "
                    "every planned sample."
                ),
            }
        )
    if meta_result.status == "completed" and meta_unexpected_failures:
        meta_result = meta_result.model_copy(
            update={
                "status": "failed",
                "detail": f"Metadata scanner raised {meta_error_type}; affected containers were not inspected.",
            }
        )
    elif meta_result.status == "completed" and meta_failures:
        meta_result = meta_result.model_copy(
            update={"status": "partial", "detail": f"{meta_failures} container(s) unreadable."}
        )

    # A before/after inventory comparison detects files added, removed, or modified
    # during the scan. It cannot detect a file changed and then restored byte-for-byte.
    dataset_stable = True
    try:
        after_inventory = build_inventory(descriptor.root, hash_files=True)
        dataset_stable = inventory_digest(inventory) == inventory_digest(after_inventory)
    except (LetheError, OSError, ValueError):
        dataset_stable = False
    if not dataset_stable:
        stability_results = [("face", face_result), ("metadata", meta_result)]
        if tabular_result is not None:
            stability_results.append(("tabular", tabular_result))
        for name, result in stability_results:
            if result.status == "completed":
                updated = result.model_copy(
                    update={
                        "status": "partial",
                        "detail": "Dataset inventory changed during scan; results are not snapshot-consistent.",
                    }
                )
                if name == "face":
                    face_result = updated
                elif name == "metadata":
                    meta_result = updated
                else:
                    tabular_result = updated

    scanners = (face_result, meta_result) + ((tabular_result,) if tabular_result else ())
    videos = tuple(results)
    summary = summarize(videos, scanners)
    if any(file.findings for file in tabular_files):
        summary = summary.model_copy(update={"overall": "findings_detected"})
    return ScanReport(
        report_id=str(uuid.uuid4()),
        created_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        lethe_version=__version__,
        dataset=ReportDataset(format=descriptor.format, format_version=descriptor.format_version),
        inventory_sha256=inventory_digest(inventory),
        path_salt=path_salt,
        dataset_stable=dataset_stable,
        file_count=len(inventory),
        sampling=policy,
        scanners=scanners,
        videos=videos,
        tabular_files=tabular_files,
        summary=summary,
    )
