# Lethe scan report

**Result:** No detections in the sampled frames. This is NOT a clean bill of health.

- Dataset format: lerobot v3.0 (25 files)
- Inventory digest: 80c13a8da5a33aa385d5ead57e406d16ae6f55604d01cb45be2e02646daabf0b
- Dataset stable during scan: yes
- Report ID: edf7e6cc-d6a5-4352-88cc-8415bf4dcaaf — created 2026-12-09T14:27:15.964670Z with Lethe 0.3.0
- Sampling target interval: 2.0s; 3–30 frames per video (actual coverage: 0.12%)

## Summary

- Videos: 1 (1 readable)
- With face detections: 0
- With an audio stream: 0
- With sensitive metadata tags: 0

## Scanners

| Scanner | Version | Status | Detail |
| --- | --- | --- | --- |
| face-detection | opencv-zoo-yunet-2023mar@sha256:8f2383e4dd3c | completed |  |
| container-metadata | pyav-18.1.1 | completed |  |

## Videos

| Video ID | Sampling | Faces | Frames with faces | Audio | Sensitive tags |
| --- | --- | --- | --- | --- | --- |
| a18bcffa1ef4 | 30/30 samples | no_detection_in_sample | 0/30 | no | - |

## Limitations

- Face detection runs on sampled frames only; no detection in the sample does not prove that a video contains no faces.
- Face detection can miss small, profile, occluded, masked or motion-blurred faces; recall depends on the selected model and sampling policy.
- Audio is detected as a stream only; speech content is not analysed.
- Metadata inspection lists tag key names only; tag values are not stored in this report.
- File identifiers are salted hashes of relative paths; they are not reversible by this report.
- No OCR, license-plate, screen-text or object-level privacy scanning is performed.
- This report is evidence of what was inspected, not a privacy or legal certification.
