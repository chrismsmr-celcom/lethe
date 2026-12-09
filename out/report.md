# Lethe scan report

**Result:** Findings detected in the inspected sample — review before sharing.

- Dataset: `video-folder` 0.1 (4 files)
- Inventory digest: `290ecbb79df1d2f4bb479ae56aca1c61c2904a4c75b3a6b018a6129477902696`
- Report ID: `54fb5c94-34ef-48b6-94ec-3c102f193cd9` — created 2026-12-09T12:41:34.332160Z with Lethe 0.2.0
- Sampling: uniform, every 2.0s, 3–30 frames per video (coverage of frames: 10.00%)

## Summary

- Videos: 3 (3 readable)
- With face detections: 1
- With an audio stream: 0
- With sensitive metadata tags: 1

## Scanners

| Scanner | Version | Status | Detail |
| --- | --- | --- | --- |
| face-detection | opencv-haar-frontalface-default@opencv-4.14.0 | completed |  |
| container-metadata | pyav-18.1.1 | completed |  |

## Videos

| Video | Faces | Frames with faces | Audio | Sensitive tags |
| --- | --- | --- | --- | --- |
| `clip_geotagged.mp4` | no_detection_in_sample | 0/3 | no | location, location-eng |
| `clip_plain.mp4` | no_detection_in_sample | 0/3 | no | - |
| `clip_with_face.mp4` | detections | 3/3 | no | - |

## Limitations

- Face detection runs on sampled frames only; no detection in the sample does not prove that a video contains no faces.
- The default detector (OpenCV Haar cascade) targets frontal faces and has limited recall on profile, small, occluded, masked or motion-blurred faces.
- Audio is detected as a stream only; speech content is not analysed.
- Metadata inspection lists tag key names only; tag values are not stored in this report.
- No OCR, license-plate, screen-text or object-level privacy scanning is performed.
- This report is evidence of what was inspected, not a privacy or legal certification.
