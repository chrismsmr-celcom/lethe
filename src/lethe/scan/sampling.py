"""Deterministic frame sampling plan."""

import math

from lethe.scan.models import SamplingPolicy

_FALLBACK_FPS = 25.0


def sample_indices(frame_count: int | None, fps: float | None, policy: SamplingPolicy) -> list[int]:
    """Return deterministic sample indices while respecting the requested cap.

    The interval defines candidate positions. If the candidate set exceeds the cap,
    candidates are uniformly thinned; the report must not describe this as the
    requested interval actually being achieved.
    """
    effective_fps = fps if fps and math.isfinite(fps) and fps > 0 else _FALLBACK_FPS
    step = max(1, round(policy.interval_seconds * effective_fps))
    if not frame_count or frame_count <= 0:
        return [i * step for i in range(policy.max_frames_per_video)]

    candidates = list(range(0, frame_count, step))
    if len(candidates) < policy.min_frames_per_video:
        count = min(policy.min_frames_per_video, frame_count)
        candidates = sorted({(2 * i + 1) * frame_count // (2 * count) for i in range(count)})
    if len(candidates) > policy.max_frames_per_video:
        count = policy.max_frames_per_video
        candidates = sorted({
            candidates[(2 * i + 1) * len(candidates) // (2 * count)]
            for i in range(count)
        })
    return candidates
