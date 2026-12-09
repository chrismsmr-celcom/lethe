"""Generate a small synthetic demo dataset (video folder) for trying Lethe end to end.

Requires the optional extras: pip install 'lethe-dataset[demo]'. The only real image used
is scikit-image's bundled public-domain astronaut portrait (NASA), so the face clip is
detectable by the default detector. No audio is generated; one clip carries a fake
location tag so the metadata scanner has something to flag.
"""

import json
from pathlib import Path

from lethe.core.errors import MediaDependencyError
from lethe.scan._deps import import_av, import_cv2

CLAIMS_EXAMPLE = {
    "provenance": {
        "provider": "Demo Co (example)",
        "acquisition_method": "synthetic demo clips",
        "source_reference": "lethe demo command",
        "license_reference": "n/a",
        "claims": ["Generated locally for testing."],
    },
    "consent": {"status": "not_applicable", "note": "Synthetic data; no real participants."},
}


def _write_clip(cv2, path: Path, frames) -> None:
    height, width = frames[0].shape[:2]
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (width, height))
    for frame in frames:
        writer.write(frame)
    writer.release()


def _add_location_tag(av, source: Path, target: Path) -> None:
    with av.open(str(source)) as inp, av.open(str(target), "w") as out:
        out.metadata["location"] = "+00.0000+000.0000/"
        in_stream = inp.streams.video[0]
        out_stream = out.add_stream_from_template(in_stream)
        for packet in inp.demux(in_stream):
            if packet.dts is None:
                continue
            packet.stream = out_stream
            out.mux(packet)


def create_demo_dataset(output_dir: Path) -> Path:
    """Create <output_dir>/dataset and <output_dir>/claims.json. Returns the dataset path."""
    try:
        import numpy as np
        from skimage import data as skdata
    except ImportError as exc:
        raise MediaDependencyError(
            "The demo needs scikit-image and numpy: pip install 'lethe-dataset[demo]'"
        ) from exc
    cv2 = import_cv2()
    av = import_av()

    dataset = output_dir / "dataset"
    if dataset.exists():
        raise MediaDependencyError(f"Refusing to overwrite existing path: {dataset}")
    dataset.mkdir(parents=True)
    (dataset / "manifest.json").write_text(
        json.dumps({"lethe_format": "video-folder", "version": "0.1", "name": "lethe-demo"}),
        encoding="utf-8",
    )

    portrait = cv2.cvtColor(skdata.astronaut(), cv2.COLOR_RGB2BGR)
    face_frames = [np.roll(portrait, shift, axis=1) for shift in range(0, 60, 2)]
    _write_clip(cv2, dataset / "clip_with_face.mp4", face_frames)

    ramp = np.tile(np.linspace(0, 255, 320, dtype=np.uint8), (240, 1))
    plain = [cv2.merge([np.roll(ramp, s * 5, axis=1)] * 3) for s in range(30)]
    _write_clip(cv2, dataset / "clip_plain.mp4", plain)

    staging = output_dir / "_staging.mp4"
    _write_clip(cv2, staging, plain)
    _add_location_tag(av, staging, dataset / "clip_geotagged.mp4")
    staging.unlink()

    (output_dir / "claims.json").write_text(json.dumps(CLAIMS_EXAMPLE, indent=2), encoding="utf-8")
    return dataset
