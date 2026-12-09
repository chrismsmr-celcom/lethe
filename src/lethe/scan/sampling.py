"""Deterministic frame sampling plan."""

import math

from lethe.scan.models import SamplingPolicy

_FALLBACK_FPS = 25.0


def sample_indices(frame_count: int | None, fps: float | None, policy: SamplingPolicy) -> list[int]:
    """Frame indices to inspect. Pure function: same inputs, same plan, no randomness."""
    effective_fps = fps if fps and math.isfinite(fps) and fps > 0 else _FALLBACK_FPS
    step = max(1, round(policy.interval_seconds * effective_fps))
    if not frame_count or frame_count <= 0:
        # Unknown length: sample at the interval until the decoder runs out.
        return [i * step for i in range(policy.max_frames_per_video)]
    wanted = math.ceil(frame_count / step)
    count = max(policy.min_frames_per_video, min(policy.max_frames_per_video, wanted))
    count = min(count, frame_count)
    return sorted({(2 * i + 1) * frame_count // (2 * count) for i in range(count)})
