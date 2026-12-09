"""Face detectors. The detector is an interface so better models can be plugged in."""

from pathlib import Path
from typing import Any, Protocol

from lethe.core.errors import MediaDependencyError
from lethe.scan._deps import import_cv2


class FaceDetector(Protocol):
    name: str
    version: str
    parameters: dict[str, str | int | float]

    def count_faces(self, frame: Any) -> int:
        """Return the number of faces detected in a BGR frame (numpy array)."""
        ...


class HaarFaceDetector:
    """OpenCV Haar cascade, bundled with OpenCV 4.x. Fast, offline, modest recall."""

    name = "opencv-haar-frontalface-default"

    def __init__(
        self,
        scale_factor: float = 1.1,
        min_neighbors: int = 5,
        min_size: int = 30,
        max_side: int = 1280,
    ) -> None:
        cv2 = import_cv2()
        if not hasattr(cv2, "CascadeClassifier"):
            raise MediaDependencyError(
                "This OpenCV build has no Haar cascade support (OpenCV 5.x). "
                "Install opencv-python-headless>=4.9,<5."
            )
        cascade = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        classifier = cv2.CascadeClassifier(str(cascade))
        if classifier.empty():
            raise MediaDependencyError(f"Cannot load Haar cascade: {cascade}")
        self._cv2 = cv2
        self._classifier = classifier
        self._scale_factor = scale_factor
        self._min_neighbors = min_neighbors
        self._min_size = min_size
        self._max_side = max_side
        self.version = f"opencv-{cv2.__version__}"
        self.parameters: dict[str, str | int | float] = {
            "scale_factor": scale_factor,
            "min_neighbors": min_neighbors,
            "min_size_px": min_size,
            "max_side_px": max_side,
        }

    def count_faces(self, frame: Any) -> int:
        cv2 = self._cv2
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        height, width = gray.shape[:2]
        longest = max(height, width)
        if longest > self._max_side:
            scale = self._max_side / longest
            gray = cv2.resize(gray, (round(width * scale), round(height * scale)))
        faces = self._classifier.detectMultiScale(
            gray,
            scaleFactor=self._scale_factor,
            minNeighbors=self._min_neighbors,
            minSize=(self._min_size, self._min_size),
        )
        return len(faces)
