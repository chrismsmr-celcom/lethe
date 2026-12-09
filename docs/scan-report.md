# Scan Report v0.1.0

Produced by `lethe scan`. A JSON document describing what was inspected and what was found.

## What is stored

Counts, frame indices, durations, stream facts and **metadata tag key names**. Never frames, face
crops, embeddings, transcripts, or tag values (a GPS value would itself be a leak).

## Binding to a dataset

`inventory_sha256` is the SHA-256 of the RFC 8785 serialization of every
`[path, size_bytes, sha256]` row. `lethe passport create --report` refuses a report whose digest
differs from the current files, so a stale report cannot be attached to a changed dataset.

## Sampling

Policy (recorded in the report): `uniform`, an interval in seconds, a minimum and a maximum number
of frames per video. Indices are evenly spaced and fully deterministic. Videos are decoded
sequentially to the last sampled frame (OpenCV seeking is unreliable), so large videos cost
decode time.

## Per-video face outcome

| Outcome | Meaning |
| --- | --- |
| detections | At least one sampled frame had a detection. |
| no_detection_in_sample | Nothing detected in the sampled frames. **Not** proof of absence. |
| unreadable | The video could not be decoded. |
| unavailable / not_run | The scanner was missing or disabled. |

## Overall result

`findings_detected` (faces, an audio stream, or sensitive tags found) > `incomplete` (a scanner or
video did not run) > `no_detections_in_sample` > `no_media_found`. `summary.complete` means every
enabled scanner ran on every video; it does not mean exhaustive: see `sampled_frame_coverage`.

## Default detector

OpenCV Haar frontal-face cascade: offline and fast, but modest recall (profile, small, masked,
occluded or blurred faces are often missed). The `FaceDetector` protocol in `lethe/scan/faces.py`
is the extension point for a stronger model.
