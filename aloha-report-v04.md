# Lethe scan report

**Result:** Findings detected in the inspected sample — review before sharing.

- Dataset format: lerobot v3.0 (25 files)
- Inventory digest: 80c13a8da5a33aa385d5ead57e406d16ae6f55604d01cb45be2e02646daabf0b
- Dataset stable during scan: yes
- Report ID: 6d233357-41d8-43bf-a754-00dd22929597 — created 2026-12-09T15:22:46.778882Z with Lethe 0.4.0
- Sampling target interval: 2.0s; 3–30 frames per video (actual coverage: 0.12%)

## Summary

- Videos: 1 (1 readable)
- Parquet files: 6 (6 readable)
- Tabular findings: 8
- With face detections: 0
- With an audio stream: 0
- With sensitive metadata tags: 0

## Scanners

| Scanner | Version | Status | Detail |
| --- | --- | --- | --- |
| face-detection | opencv-zoo-yunet-2023mar@sha256:8f2383e4dd3c | completed |  |
| container-metadata | pyav-18.1.1 | completed |  |
| parquet-tabular | pyarrow-26.0.1 | completed |  |

## Videos

| Video ID | Sampling | Faces | Frames with faces | Audio | Sensitive tags |
| --- | --- | --- | --- | --- | --- |
| c464f7098977 | 30/30 samples | no_detection_in_sample | 0/30 | no | - |

## Parquet findings

| File ID | Rows examined | Scan | Column | Category | Severity | Value matches |
| --- | ---: | --- | --- | --- | --- | ---: |
| 1be78d28eeb2 | 7500 | complete | observation.state | motion_or_control_data | review | 0 |
| 1be78d28eeb2 | 7500 | complete | action | motion_or_control_data | review | 0 |
| e1a56941617e | 7500 | complete | observation.state | motion_or_control_data | review | 0 |
| e1a56941617e | 7500 | complete | action | motion_or_control_data | review | 0 |
| c8ddef14c009 | 7500 | complete | observation.state | motion_or_control_data | review | 0 |
| c8ddef14c009 | 7500 | complete | action | motion_or_control_data | review | 0 |
| 6aaf94ddc648 | 2500 | complete | observation.state | motion_or_control_data | review | 0 |
| 6aaf94ddc648 | 2500 | complete | action | motion_or_control_data | review | 0 |
| 045a1fc3d36c | 50 | complete | - | - | - | 0 |
| 4a23432372e1 | 1 | complete | - | - | - | 0 |

## Limitations

- Face detection runs on sampled frames only; no detection in the sample does not prove that a video contains no faces.
- Face detection can miss small, profile, occluded, masked or motion-blurred faces; recall depends on the selected model and sampling policy.
- Audio is detected as a stream only; speech content is not analysed.
- Metadata inspection lists tag key names only; tag values are not stored in this report.
- File identifiers are salted hashes of relative paths; they are not reversible by this report.
- Parquet scanning checks schema labels and selected string patterns only; it does not infer identity from numeric trajectories.
- Motion and robot-control columns are flagged for review, not classified as personal data by themselves.
- Parquet values are streamed in bounded batches; reports contain aggregate counts and column names, never cell values.
- No OCR, license-plate, screen-text or object-level privacy scanning is performed.
- This report is evidence of what was inspected, not a privacy or legal certification.
