# Scan Report v0.2.0

Produced by Lethe scan. The report records what was inspected and what was found.

## Stored data and privacy

The report stores counts, frame indices, durations, stream facts, metadata tag key names,
a salted path identifier for each video, and an inventory digest. It does not store raw
dataset paths, frames, face crops, embeddings, transcripts, or metadata tag values.

Path identifiers are pseudonyms, not anonymization. The salt is included so the passport
verifier can recompute identifiers; a party with the salt may guess common relative paths.
Do not publish reports if even this metadata is sensitive.

## Binding to a dataset

inventory_sha256 is the SHA-256 of the RFC 8785 serialization of every
[path, size_bytes, sha256] inventory row. Raw paths are not included in the report.
The Dataset Passport stores the same digest and salt, plus path identifiers and file hashes.
lethe passport create refuses a report whose inventory digest differs from the current files.

## Sampling and decoding

The interval is a target used to build candidate frame positions. If the candidate count
exceeds max_frames_per_video, candidates are uniformly thinned to respect the cap. Therefore
the actual spacing can be larger than interval_seconds. The report records the planned sample
count, decoded indices and whether every planned sample was decoded.

A video with one or more decoded frames but missing planned samples is readable but incomplete.
A video with no decoded sample is unreadable. Scanner status becomes partial if any video is
unreadable or does not yield every planned sample.

Videos are decoded sequentially to the last requested frame. This avoids unreliable seeking,
but long videos can require substantial decode time.

## Dataset stability

Lethe hashes the inventory before scanning and again after scanning. A changed inventory marks
the report unstable and enabled scanners partial. This detects files added, removed or modified
during the scan. It cannot detect a file changed and then restored byte-for-byte between checks;
this is not an immutable filesystem snapshot.

## Per-video face outcome

| Outcome | Meaning |
| --- | --- |
| detections | At least one sampled frame had a detection. |
| no_detection_in_sample | Nothing detected in the sampled frames. Not proof of absence. |
| unreadable | No planned frame could be decoded. |
| failed | The detector raised an unexpected runtime error. |
| unavailable / not_run | The scanner was missing or disabled. |

## Overall result

findings_detected (faces, an audio stream, or sensitive tags found) takes precedence over
incomplete. incomplete means a scanner did not run fully, a video was unreadable, sampling
was partial, or the dataset changed during scanning. no_detections_in_sample is only possible
when all enabled scanners completed all planned samples. no_media_found means no video files
were available; summary.complete is false in this case.

## Face detector selection

The CLI defaults to auto selection: if the pinned YuNet model is installed, Lethe uses it;
otherwise it falls back to the bundled OpenCV Haar frontal-face cascade. Use
lethe model download yunet for the one-time explicit download. The model is pinned to an
OpenCV Zoo revision and SHA-256 verified before use; its upstream model files are MIT licensed.
Use --face-model haar to force the offline fallback or --face-model yunet to require YuNet.

YuNet is a lightweight ONNX face detector. OpenCV Zoo reports WIDER Face AP values of
0.8844 (easy), 0.8656 (medium), and 0.7503 (hard) for its evaluation setup. These published
benchmark scores are not a Lethe-specific accuracy guarantee. YuNet is trained for faces
roughly 10–300 pixels in size and can still miss small, profile, occluded, masked or blurred
faces. The FaceDetector protocol remains the extension point for future models.
