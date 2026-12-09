"""Domain exceptions."""


class LetheError(Exception):
    """Base exception for expected Lethe failures."""


class DatasetDetectionError(LetheError):
    """Raised when a directory is not a supported dataset."""


class DatasetValidationError(LetheError):
    """Raised when a detected dataset is structurally invalid."""


class UnsafeDatasetError(LetheError):
    """Raised when a dataset contains unsafe filesystem entries."""
