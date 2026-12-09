"""Human-readable rendering of a scan report."""

from lethe.scan.models import ScanReport

_HEADLINES = {
    "findings_detected": "Findings detected in the inspected sample — review before sharing.",
    "incomplete": "Scan incomplete — some scanners or videos could not run. No clean claim.",
    "no_detections_in_sample": "No detections in the sampled frames. This is NOT a clean bill of health.",
    "no_media_found": "No video files were found; nothing was inspected.",
}


def render_markdown(report: ScanReport) -> str:
    s = report.summary
    coverage = "unknown" if s.sampled_frame_coverage is None else f"{s.sampled_frame_coverage:.2%}"
    lines = [
        "# Lethe scan report",
        "",
        f"**Result:** {_HEADLINES[s.overall]}",
        "",
        (
            f"- Dataset: `{report.dataset.format}` {report.dataset.format_version} "
            f"({report.file_count} files)"
        ),
        f"- Inventory digest: `{report.inventory_sha256}`",
        (
            f"- Report ID: `{report.report_id}` — created {report.created_at} "
            f"with Lethe {report.lethe_version}"
        ),
        (
            f"- Sampling: {report.sampling.strategy}, every {report.sampling.interval_seconds}s, "
            f"{report.sampling.min_frames_per_video}–{report.sampling.max_frames_per_video} "
            f"frames per video (coverage of frames: {coverage})"
        ),
        "",
        "## Summary",
        "",
        f"- Videos: {s.videos_total} ({s.videos_readable} readable)",
        f"- With face detections: {s.videos_with_face_detections}",
        f"- With an audio stream: {s.videos_with_audio}",
        f"- With sensitive metadata tags: {s.videos_with_sensitive_metadata}",
        "",
        "## Scanners",
        "",
        "| Scanner | Version | Status | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for scanner in report.scanners:
        lines.append(f"| {scanner.name} | {scanner.version} | {scanner.status} | "
                     f"{scanner.detail or ''} |")
    lines += ["", "## Videos", ""]
    if report.videos:
        lines += [
            "| Video | Faces | Frames with faces | Audio | Sensitive tags |",
            "| --- | --- | --- | --- | --- |",
        ]
        for v in report.videos:
            audio = "unknown" if v.has_audio is None else ("yes" if v.has_audio else "no")
            tags = ", ".join(v.sensitive_metadata_keys) or "-"
            lines.append(f"| `{v.path}` | {v.face_outcome} | {v.frames_with_faces}/"
                         f"{len(v.sampled_frame_indices)} | {audio} | {tags} |")
    else:
        lines.append("_No videos._")
    lines += ["", "## Limitations", ""] + [f"- {item}" for item in report.limitations] + [""]
    return "\n".join(lines)
