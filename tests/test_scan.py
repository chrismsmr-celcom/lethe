import json
from pathlib import Path
from typing import Any, ClassVar

import pytest

pytest.importorskip("cv2")
pytest.importorskip("av")
import cv2
import numpy as np

from lethe.demo import create_demo_dataset
from lethe.scan import SamplingPolicy, render_markdown, run_scan
from lethe.scan.metadata import is_sensitive_key


def write_video(path: Path, frames: int = 30, size: tuple[int, int] = (160, 120)) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, size)
    for i in range(frames):
        writer.write(np.full((size[1], size[0], 3), (i * 5) % 255, dtype=np.uint8))
    writer.release()


def make_folder(root: Path) -> Path:
    root.mkdir(parents=True)
    (root / "manifest.json").write_text(
        json.dumps({"lethe_format": "video-folder"}), encoding="utf-8"
    )
    return root


class FakeDetector:
    name = "fake"
    version = "0"
    parameters: ClassVar[dict[str, str | int | float]] = {}

    def __init__(self, faces: int) -> None:
        self.faces = faces

    def count_faces(self, frame: Any) -> int:
        return self.faces


def test_detections_are_reported_with_counts_only(tmp_path: Path) -> None:
    root = make_folder(tmp_path / "ds")
    write_video(root / "a.mp4")
    report = run_scan(root, face_detector=FakeDetector(2))
    video = report.videos[0]
    assert video.face_outcome == "detections"
    assert video.max_faces_in_frame == 2
    assert video.frames_with_faces == len(video.sampled_frame_indices)
    assert report.summary.overall == "findings_detected"
    # The report holds only counts and indices: no image payloads of any kind.
    assert set(video.model_dump()) == {
        "path", "readable", "width", "height", "fps", "frame_count", "duration_seconds",
        "sampled_frame_indices", "has_audio", "metadata_keys", "sensitive_metadata_keys",
        "face_outcome", "frames_with_faces", "total_face_detections", "max_faces_in_frame",
    }


def test_no_detection_is_never_called_clean(tmp_path: Path) -> None:
    root = make_folder(tmp_path / "ds")
    write_video(root / "a.mp4")
    report = run_scan(root, face_detector=FakeDetector(0), metadata=False)
    assert report.videos[0].face_outcome == "no_detection_in_sample"
    assert report.summary.overall == "incomplete"  # metadata scanner did not run
    full = run_scan(root, face_detector=FakeDetector(0))
    assert full.summary.overall == "no_detections_in_sample"
    assert "NOT a clean bill of health" in render_markdown(full)


def test_unreadable_video_makes_scan_incomplete(tmp_path: Path) -> None:
    root = make_folder(tmp_path / "ds")
    (root / "broken.mp4").write_bytes(b"not a video")
    report = run_scan(root, face_detector=FakeDetector(0))
    assert report.videos[0].readable is False
    assert report.videos[0].face_outcome == "unreadable"
    assert report.summary.overall == "incomplete"
    assert report.summary.complete is False


def test_dataset_without_videos(tmp_path: Path) -> None:
    root = make_folder(tmp_path / "ds")
    assert run_scan(root, face_detector=FakeDetector(0)).summary.overall == "no_media_found"


def test_sampling_respects_policy(tmp_path: Path) -> None:
    root = make_folder(tmp_path / "ds")
    write_video(root / "a.mp4", frames=100)
    policy = SamplingPolicy(interval_seconds=1, min_frames_per_video=2, max_frames_per_video=4)
    report = run_scan(root, policy=policy, face_detector=FakeDetector(0))
    assert len(report.videos[0].sampled_frame_indices) == 4


def test_demo_dataset_finds_real_face_and_location_tag(tmp_path: Path) -> None:
    pytest.importorskip("skimage")
    dataset = create_demo_dataset(tmp_path / "demo")
    report = run_scan(dataset)
    by_name = {v.path: v for v in report.videos}
    assert by_name["clip_with_face.mp4"].face_outcome == "detections"
    assert by_name["clip_plain.mp4"].face_outcome == "no_detection_in_sample"
    assert by_name["clip_geotagged.mp4"].sensitive_metadata_keys
    assert report.summary.videos_with_sensitive_metadata == 1
    # values of tags must never be stored
    assert "+00.0000" not in report.model_dump_json()


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("location", True),
        ("com.apple.quicktime.location.ISO6709", True),
        ("creation_time", True),
        ("com.apple.quicktime.model", True),
        ("encoder", False),
        ("handler_name", False),
    ],
)
def test_sensitive_key_detection(key: str, expected: bool) -> None:
    assert is_sensitive_key(key) is expected
