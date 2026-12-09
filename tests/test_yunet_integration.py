from pathlib import Path

import cv2
import pytest
from skimage import data

from lethe.scan.faces import YuNetFaceDetector, create_face_detector


def test_yunet_detects_face_in_reference_image() -> None:
    detector = create_face_detector("yunet")
    image = cv2.cvtColor(data.astronaut(), cv2.COLOR_RGB2BGR)
    assert isinstance(detector, YuNetFaceDetector)
    assert detector.count_faces(image) >= 1
